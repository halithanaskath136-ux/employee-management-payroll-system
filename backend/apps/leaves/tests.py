from datetime import date

from django.test import TestCase

from apps.attendance.models import Attendance
from apps.common.testing import client_for, make_admin, make_employee
from apps.leaves.models import LeaveRequest


class LeaveTests(TestCase):
    def setUp(self):
        self.admin = client_for(make_admin())
        self.emp = make_employee("emp1")
        self.client_emp = client_for(self.emp.user)

    def apply(self, start="2026-03-02", end="2026-03-04", client=None, **extra):
        body = {"leave_type": "SICK", "start_date": start, "end_date": end, "reason": "Unwell", **extra}
        return (client or self.client_emp).post("/api/leaves/", body, format="json")

    def test_employee_applies_for_self_as_pending(self):
        res = self.apply()
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["status"], "PENDING")
        self.assertEqual(res.data["total_days"], 3)

    def test_employee_cannot_apply_for_someone_else(self):
        other = make_employee("emp2", "Ravi", "S")
        res = self.apply(employee=other.pk)
        self.assertEqual(LeaveRequest.objects.get(pk=res.data["id"]).employee, self.emp)

    def test_end_before_start_and_overlap_rejected(self):
        self.assertEqual(self.apply("2026-03-05", "2026-03-01").status_code, 400)
        self.apply()
        self.assertEqual(self.apply("2026-03-03", "2026-03-06").status_code, 400)

    def test_admin_approval_marks_attendance_on_leave(self):
        leave_id = self.apply("2026-03-06", "2026-03-10").data["id"]  # Fri .. Tue
        res = self.admin.post(f"/api/leaves/{leave_id}/approve/", {"admin_comment": "Get well soon"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "APPROVED")
        days = set(Attendance.objects.filter(employee=self.emp, status="ON_LEAVE").values_list("date", flat=True))
        self.assertEqual(days, {date(2026, 3, 6), date(2026, 3, 9), date(2026, 3, 10)})  # weekend skipped
        self.assertEqual(self.admin.post(f"/api/leaves/{leave_id}/reject/").status_code, 400)

    def test_employee_cannot_approve_and_sees_only_own(self):
        leave_id = self.apply().data["id"]
        self.assertEqual(self.client_emp.post(f"/api/leaves/{leave_id}/approve/").status_code, 403)
        other = make_employee("emp2", "Ravi", "S")
        self.apply("2026-04-01", "2026-04-01", client=client_for(other.user))
        self.assertEqual(self.client_emp.get("/api/leaves/").data["count"], 1)
        self.assertEqual(self.admin.get("/api/leaves/").data["count"], 2)

    def test_only_pending_requests_can_be_cancelled(self):
        leave_id = self.apply().data["id"]
        self.admin.post(f"/api/leaves/{leave_id}/reject/")
        self.assertEqual(self.client_emp.delete(f"/api/leaves/{leave_id}/").status_code, 400)
