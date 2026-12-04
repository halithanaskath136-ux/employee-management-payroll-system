"""
Payroll calculation rules (kept in one place so they are easy to read and test).

Working days     = Monday-Friday days in the month.
Unpaid days      = working days that are ABSENT, plus approved UNPAID-leave days,
                   plus working days before the employee's joining date,
                   plus 0.5 for every HALF_DAY.
Gross            = basic + HRA + conveyance + other allowances.
Absence deduction= gross / working days * unpaid days.
PF               = basic * pf_percent / 100
Income tax       = gross * tax_percent / 100
Net salary       = gross - (PF + tax + professional tax + other deductions + absence deduction), never below 0.
"""
from calendar import monthrange
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from apps.attendance.models import Attendance
from apps.common.dates import weekdays_between
from apps.leaves.models import LeaveRequest

from .models import Payroll


def D(value):
    """Always work with Decimal (never float) when handling money."""
    return value if isinstance(value, Decimal) else Decimal(str(value))


def money(value):
    return D(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_payroll(employee, structure, month, year):
    first = date(year, month, 1)
    last = date(year, month, monthrange(year, month)[1])
    working_dates = set(weekdays_between(first, last))
    working_days = len(working_dates)

    attendance = Attendance.objects.filter(employee=employee, date__range=(first, last))
    absent = set(attendance.filter(status=Attendance.Status.ABSENT).values_list("date", flat=True))
    half = set(attendance.filter(status=Attendance.Status.HALF_DAY).values_list("date", flat=True))

    unpaid_leave = set()
    leaves = LeaveRequest.objects.filter(
        employee=employee,
        status=LeaveRequest.Status.APPROVED,
        leave_type=LeaveRequest.LeaveType.UNPAID,
        start_date__lte=last,
        end_date__gte=first,
    )
    for leave in leaves:
        unpaid_leave |= set(weekdays_between(max(leave.start_date, first), min(leave.end_date, last)))

    before_joining = {d for d in working_dates if d < employee.date_of_joining}
    unpaid_dates = (absent | unpaid_leave | before_joining) & working_dates
    half_days = (half & working_dates) - unpaid_dates
    unpaid_days = Decimal(len(unpaid_dates)) + Decimal("0.5") * len(half_days)

    basic, hra = D(structure.basic_salary), D(structure.hra)
    conveyance, other = D(structure.conveyance_allowance), D(structure.other_allowances)
    gross = basic + hra + conveyance + other
    per_day = gross / working_days if working_days else Decimal("0")
    absence = min(money(per_day * unpaid_days), money(gross))
    pf = money(basic * D(structure.pf_percent) / 100)
    tax = money(gross * D(structure.tax_percent) / 100)
    total_deductions = money(pf + tax + D(structure.professional_tax) + D(structure.other_deductions) + absence)
    net = max(money(gross) - total_deductions, Decimal("0.00"))

    return {
        "working_days": working_days,
        "unpaid_days": unpaid_days,
        "basic_salary": money(basic),
        "hra": money(hra),
        "conveyance_allowance": money(conveyance),
        "other_allowances": money(other),
        "gross_earnings": money(gross),
        "pf_deduction": pf,
        "tax_deduction": tax,
        "professional_tax": money(structure.professional_tax),
        "other_deductions": money(structure.other_deductions),
        "absence_deduction": absence,
        "total_deductions": total_deductions,
        "net_salary": net,
    }


def process_month(employees, month, year):
    """Create or refresh DRAFT payrolls. PAID payrolls are never touched."""
    last_day = date(year, month, monthrange(year, month)[1])
    summary = {"created": 0, "updated": 0, "skipped": []}
    for employee in employees:
        structure = getattr(employee, "salary_structure", None)
        if structure is None:
            summary["skipped"].append({"employee_id": employee.employee_id, "reason": "No salary structure defined."})
            continue
        if employee.date_of_joining > last_day:
            summary["skipped"].append({"employee_id": employee.employee_id, "reason": "Joined after this month."})
            continue
        existing = Payroll.objects.filter(employee=employee, month=month, year=year).first()
        if existing and existing.status == Payroll.Status.PAID:
            summary["skipped"].append({"employee_id": employee.employee_id, "reason": "Already paid."})
            continue
        values = calculate_payroll(employee, structure, month, year)
        if existing:
            for key, value in values.items():
                setattr(existing, key, value)
            existing.save()
            summary["updated"] += 1
        else:
            Payroll.objects.create(employee=employee, month=month, year=year, **values)
            summary["created"] += 1
    return summary
