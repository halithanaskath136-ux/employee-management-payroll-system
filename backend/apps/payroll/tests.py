from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from apps.attendance.models import Attendance
from apps.common.testing import client_for, make_admin, make_employee
from apps.leaves.models import LeaveRequest
from apps.payroll.models import Payroll, SalaryStructure
from apps.payroll.services import calculate_payroll


def structure_for(employee, basic=50000):
    return SalaryStructure.objects.create(
        employee=employee, basic_salary=basic, hra=20000, conveyance_allowance=1600, other_allowances=2000,
        pf_percent=12, tax_percent=5, professional_tax=200, other_deductions=0, effective_from=date(2024, 1, 1))


def previous_month():
    first = timezone.localdate().replace(day=1)
    last = first - timedelta(days=1)
    return last.month, last.year


class PayrollCalculationTests(TestCase):
    def setUp(self):
        self.emp = make_employee("emp1", joined=date(2024, 1, 1))
        self.structure = structure_for(self.emp)

    def test_full_attendance_month(self):
        # March 2026 has 22 working days (Mon-Fri).
        values = calculate_payroll(self.emp, self.structure, 3, 2026)
        self.assertEqual(values["working_days"], 22)
        self.assertEqual(values["gross_earnings"], Decimal("73600.00"))
        self.assertEqual(values["pf_deduction"], Decimal("6000.00"))
        self.assertEqual(values["tax_deduction"], Decimal("3680.00"))
        self.assertEqual(values["absence_deduction"], Decimal("0.00"))
        self.assertEqual(values["net_salary"], Decimal("63720.00"))

    def test_absent_half_day_and_unpaid_leave_without_double_counting(self):
        for d in (10, 11, 16):
            Attendance.objects.create(employee=self.emp, date=date(2026, 3, d), status="ABSENT")
        Attendance.objects.create(employee=self.emp, date=date(2026, 3, 12), status="HALF_DAY")
        LeaveRequest.objects.create(employee=self.emp, leave_type="UNPAID", start_date=date(2026, 3, 16),
                                    end_date=date(2026, 3, 17), reason="x", status="APPROVED")
        # Paid leave must not be deducted.
        LeaveRequest.objects.create(employee=self.emp, leave_type="SICK", start_date=date(2026, 3, 23),
                                    end_date=date(2026, 3, 24), reason="x", status="APPROVED")
        values = calculate_payroll(self.emp, self.structure, 3, 2026)
        self.assertEqual(values["unpaid_days"], Decimal("4.5"))  # 10, 11, 16, 17 + half day
        self.assertEqual(values["absence_deduction"], Decimal("15054.55"))
        self.assertEqual(values["total_deductions"], Decimal("24934.55"))
        self.assertEqual(values["net_salary"], Decimal("48665.45"))

    def test_days_before_joining_are_unpaid(self):
        joiner = make_employee("emp2", "New", "Joiner", joined=date(2026, 3, 16))
        values = calculate_payroll(joiner, structure_for(joiner), 3, 2026)
        self.assertEqual(values["unpaid_days"], Decimal("10"))  # Mar 2-13


class PayrollApiTests(TestCase):
    def setUp(self):
        self.admin = client_for(make_admin())
        self.emp = make_employee("emp1", joined=date(2020, 1, 1))
        self.no_salary = make_employee("emp2", "Ravi", "S", joined=date(2020, 1, 1))
        structure_for(self.emp)
        self.month, self.year = previous_month()

    def process(self):
        return self.admin.post("/api/payroll/process/", {"month": self.month, "year": self.year}, format="json")

    def test_process_creates_updates_and_skips(self):
        first = self.process()
        self.assertEqual(first.status_code, 200, first.data)
        self.assertEqual(first.data["created"], 1)
        self.assertEqual(first.data["skipped"][0]["employee_id"], self.no_salary.employee_id)
        again = self.process()
        self.assertEqual((again.data["created"], again.data["updated"]), (0, 1))
        self.assertEqual(Payroll.objects.count(), 1)  # no duplicates

    def test_paid_payroll_is_not_recalculated_or_deleted(self):
        self.process()
        payroll = Payroll.objects.get()
        self.assertEqual(self.admin.post(f"/api/payroll/{payroll.pk}/mark-paid/").status_code, 200)
        self.assertEqual(self.admin.post(f"/api/payroll/{payroll.pk}/mark-paid/").status_code, 400)
        reasons = [x["reason"] for x in self.process().data["skipped"]]
        self.assertIn("Already paid.", reasons)
        self.assertEqual(self.admin.delete(f"/api/payroll/{payroll.pk}/").status_code, 400)

    def test_future_month_and_bad_input_rejected(self):
        nxt = timezone.localdate().replace(day=1) + timedelta(days=32)
        res = self.admin.post("/api/payroll/process/", {"month": nxt.month, "year": nxt.year}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.admin.post("/api/payroll/process/", {"month": 13, "year": 2026}, format="json").status_code, 400)

    def test_employee_sees_only_own_paid_payslips(self):
        self.process()
        payroll = Payroll.objects.get()
        client = client_for(self.emp.user)
        self.assertEqual(client.get("/api/payroll/").data["count"], 0)  # still a draft
        self.assertEqual(client.post("/api/payroll/process/", {"month": self.month, "year": self.year}).status_code, 403)
        self.admin.post(f"/api/payroll/{payroll.pk}/mark-paid/")
        self.assertEqual(client.get("/api/payroll/").data["count"], 1)
        other_client = client_for(self.no_salary.user)
        self.assertEqual(other_client.get(f"/api/payroll/{payroll.pk}/payslip/").status_code, 404)

    def test_payslip_is_a_pdf(self):
        self.process()
        payroll = Payroll.objects.get()
        res = self.admin.get(f"/api/payroll/{payroll.pk}/payslip/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "application/pdf")
        self.assertTrue(res.content.startswith(b"%PDF"))
        self.assertIn("attachment", res["Content-Disposition"])

    def test_salary_structure_validation_and_scope(self):
        bad = self.admin.post("/api/salary-structures/", {
            "employee": self.no_salary.pk, "basic_salary": "-5", "pf_percent": "120", "effective_from": "2025-01-01"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertIn("basic_salary", bad.data)
        self.assertIn("pf_percent", bad.data)
        duplicate = self.admin.post("/api/salary-structures/", {
            "employee": self.emp.pk, "basic_salary": "1000", "effective_from": "2025-01-01"}, format="json")
        self.assertEqual(duplicate.status_code, 400)
        structure_for(self.no_salary, 30000)
        client = client_for(self.emp.user)
        self.assertEqual(client.get("/api/salary-structures/").data["count"], 1)
        self.assertEqual(client.post("/api/salary-structures/", {}, format="json").status_code, 403)
