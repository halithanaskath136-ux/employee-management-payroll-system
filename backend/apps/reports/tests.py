from django.test import TestCase
from django.utils import timezone

from apps.attendance.models import Attendance
from apps.common.testing import client_for, make_admin, make_department, make_employee
from apps.leaves.models import LeaveRequest


class ReportTests(TestCase):
    def setUp(self):
        self.admin = client_for(make_admin())
        self.dept = make_department()
        self.emp = make_employee("emp1", department=self.dept)
        self.today = timezone.localdate()

    def test_admin_dashboard_numbers(self):
        Attendance.objects.create(employee=self.emp, date=self.today, status="PRESENT")
        LeaveRequest.objects.create(employee=self.emp, leave_type="SICK", start_date=self.today, end_date=self.today, reason="x")
        data = self.admin.get("/api/dashboard/").data
        self.assertEqual(data["role"], "ADMIN")
        self.assertEqual(data["total_employees"], 1)
        self.assertEqual(data["present_today"], 1)
        self.assertEqual(data["pending_leaves"], 1)
        self.assertEqual(len(data["attendance_trend"]), 7)
        self.assertEqual(len(data["payroll_trend"]), 6)
        self.assertEqual(data["department_headcount"][0]["count"], 1)

    def test_employee_dashboard_is_personal_only(self):
        data = client_for(self.emp.user).get("/api/dashboard/").data
        self.assertEqual(data["role"], "EMPLOYEE")
        self.assertNotIn("total_employees", data)

    def test_reports_are_admin_only(self):
        client = client_for(self.emp.user)
        for name in ("headcount", "attendance", "payroll", "leaves"):
            self.assertEqual(client.get(f"/api/reports/{name}/").status_code, 403, name)

    def test_report_shapes_and_validation(self):
        Attendance.objects.create(employee=self.emp, date=self.today, status="ABSENT")
        att = self.admin.get(f"/api/reports/attendance/?month={self.today.month}&year={self.today.year}").data
        self.assertEqual(att["rows"][0]["absent"], 1)
        self.assertEqual(len(self.admin.get("/api/reports/payroll/").data["monthly"]), 12)
        self.assertEqual(self.admin.get("/api/reports/attendance/?month=13").status_code, 400)
        self.assertEqual(self.admin.get("/api/reports/attendance/?month=abc").status_code, 400)
        self.assertIn("by_department", self.admin.get("/api/reports/headcount/").data)
        self.assertIn("by_type", self.admin.get("/api/reports/leaves/").data)
