"""Dashboard numbers and report endpoints (charts in the React app read from these)."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.attendance.models import Attendance
from apps.common.permissions import IsAdminRole, is_admin
from apps.employees.models import Department, Employee
from apps.leaves.models import LeaveRequest
from apps.payroll.models import Payroll
from apps.performance.models import PerformanceReview


def _int_param(request, name, default, low, high):
    raw = request.query_params.get(name)
    if raw in (None, ""):
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValidationError({name: ["Must be a whole number."]})
    if not low <= value <= high:
        raise ValidationError({name: [f"Must be between {low} and {high}."]})
    return value


def _float(value):
    return float(value or Decimal("0"))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard(request):
    today = timezone.localdate()
    if is_admin(request.user):
        active = Employee.objects.filter(status=Employee.Status.ACTIVE)
        today_records = Attendance.objects.filter(date=today)

        start = today - timedelta(days=6)
        grouped = {
            row["date"]: row
            for row in Attendance.objects.filter(date__gte=start, date__lte=today)
            .values("date")
            .annotate(
                present=Count("id", filter=Q(status__in=[Attendance.Status.PRESENT, Attendance.Status.HALF_DAY])),
                absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)),
                on_leave=Count("id", filter=Q(status=Attendance.Status.ON_LEAVE)),
            )
        }
        attendance_trend = []
        for i in range(7):
            day = start + timedelta(days=i)
            row = grouped.get(day, {})
            attendance_trend.append(
                {"date": day.isoformat(), "present": row.get("present", 0),
                 "absent": row.get("absent", 0), "on_leave": row.get("on_leave", 0)}
            )

        months = []
        year, month = today.year, today.month
        for _ in range(6):
            months.append((year, month))
            month -= 1
            if month == 0:
                year, month = year - 1, 12
        months.reverse()
        totals = {
            (r["year"], r["month"]): r["total"]
            for r in Payroll.objects.filter(year__gte=months[0][0]).values("year", "month").annotate(total=Sum("net_salary"))
        }
        payroll_trend = [{"label": f"{y}-{m:02d}", "net": _float(totals.get((y, m)))} for y, m in months]

        return Response({
            "role": "ADMIN",
            "total_employees": active.count(),
            "total_departments": Department.objects.count(),
            "present_today": today_records.filter(status__in=[Attendance.Status.PRESENT, Attendance.Status.HALF_DAY]).count(),
            "on_leave_today": today_records.filter(status=Attendance.Status.ON_LEAVE).count(),
            "pending_leaves": LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).count(),
            "payroll_this_month": _float(
                Payroll.objects.filter(year=today.year, month=today.month).aggregate(t=Sum("net_salary"))["t"]
            ),
            "department_headcount": list(
                Department.objects.annotate(count=Count("employees", filter=Q(employees__status=Employee.Status.ACTIVE)))
                .order_by("name").values("name", "count")
            ),
            "attendance_trend": attendance_trend,
            "payroll_trend": payroll_trend,
        })

    employee = getattr(request.user, "employee", None)
    if employee is None:
        return Response({"role": "EMPLOYEE", "has_profile": False})
    month_records = Attendance.objects.filter(employee=employee, date__year=today.year, date__month=today.month)
    latest_payroll = Payroll.objects.filter(employee=employee, status=Payroll.Status.PAID).order_by("-year", "-month").first()
    latest_review = PerformanceReview.objects.filter(employee=employee).first()
    return Response({
        "role": "EMPLOYEE",
        "has_profile": True,
        "days_present_this_month": month_records.filter(status=Attendance.Status.PRESENT).count(),
        "days_absent_this_month": month_records.filter(status=Attendance.Status.ABSENT).count(),
        "pending_leaves": LeaveRequest.objects.filter(employee=employee, status=LeaveRequest.Status.PENDING).count(),
        "latest_net_salary": _float(latest_payroll.net_salary) if latest_payroll else None,
        "latest_net_salary_period": f"{latest_payroll.year}-{latest_payroll.month:02d}" if latest_payroll else None,
        "latest_rating": latest_review.rating if latest_review else None,
    })


@api_view(["GET"])
@permission_classes([IsAdminRole])
def headcount_report(request):
    employees = Employee.objects.all()
    return Response({
        "by_department": list(
            Department.objects.annotate(count=Count("employees")).order_by("name").values("name", "count")
        ),
        "by_status": list(employees.values("status").annotate(count=Count("id")).order_by("status")),
        "by_gender": list(employees.values("gender").annotate(count=Count("id")).order_by("gender")),
    })


@api_view(["GET"])
@permission_classes([IsAdminRole])
def attendance_report(request):
    today = timezone.localdate()
    month = _int_param(request, "month", today.month, 1, 12)
    year = _int_param(request, "year", today.year, 2000, 2100)
    in_month = Q(attendance_records__date__month=month, attendance_records__date__year=year)
    rows = (
        Employee.objects.filter(status=Employee.Status.ACTIVE)
        .select_related("department")
        .annotate(
            present=Count("attendance_records", filter=in_month & Q(attendance_records__status="PRESENT")),
            absent=Count("attendance_records", filter=in_month & Q(attendance_records__status="ABSENT")),
            half_day=Count("attendance_records", filter=in_month & Q(attendance_records__status="HALF_DAY")),
            on_leave=Count("attendance_records", filter=in_month & Q(attendance_records__status="ON_LEAVE")),
        )
        .order_by("employee_id")
    )
    return Response({
        "month": month, "year": year,
        "rows": [
            {"employee_id": e.employee_id, "name": e.full_name, "department": e.department.name,
             "present": e.present, "absent": e.absent, "half_day": e.half_day, "on_leave": e.on_leave}
            for e in rows
        ],
    })


@api_view(["GET"])
@permission_classes([IsAdminRole])
def payroll_report(request):
    year = _int_param(request, "year", timezone.localdate().year, 2000, 2100)
    payrolls = Payroll.objects.filter(year=year)
    monthly_map = {
        r["month"]: r
        for r in payrolls.values("month").annotate(
            employees=Count("id"), gross=Sum("gross_earnings"), deductions=Sum("total_deductions"), net=Sum("net_salary")
        )
    }
    monthly = []
    for m in range(1, 13):
        r = monthly_map.get(m, {})
        monthly.append({
            "month": m, "employees": r.get("employees", 0),
            "gross": _float(r.get("gross")), "deductions": _float(r.get("deductions")), "net": _float(r.get("net")),
        })
    by_department = [
        {"department": r["employee__department__name"], "net": _float(r["net"])}
        for r in payrolls.values("employee__department__name").annotate(net=Sum("net_salary")).order_by("employee__department__name")
    ]
    return Response({"year": year, "monthly": monthly, "by_department": by_department})


@api_view(["GET"])
@permission_classes([IsAdminRole])
def leave_report(request):
    year = _int_param(request, "year", timezone.localdate().year, 2000, 2100)
    leaves = LeaveRequest.objects.filter(start_date__year=year)
    return Response({
        "year": year,
        "by_type": list(leaves.values("leave_type").annotate(count=Count("id")).order_by("leave_type")),
        "by_status": list(leaves.values("status").annotate(count=Count("id")).order_by("status")),
    })
