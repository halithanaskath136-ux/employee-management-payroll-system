from datetime import time, timedelta

from django.test import TestCase
from django.utils import timezone

from apps.common.testing import client_for, make_admin, make_employee
from apps.attendance.models import Attendance


class AttendanceTests(TestCase):
    def setUp(self):
        self.admin = client_for(make_admin())
        self.emp = make_employee("emp1")
        self.other = make_employee("emp2", "Ravi", "S")
        self.today = timezone.localdate()

    def test_admin_records_attendance_once_per_day(self):
        body = {"employee": self.emp.pk, "date": str(self.today), "status": "PRESENT"}
        self.assertEqual(self.admin.post("/api/attendance/", body, format="json").status_code, 201)
        dup = self.admin.post("/api/attendance/", body, format="json")
        self.assertEqual(dup.status_code, 400)

    def test_future_date_and_bad_times_rejected(self):
        future = self.admin.post("/api/attendance/", {
            "employee": self.emp.pk, "date": str(self.today + timedelta(days=2)), "status": "PRESENT"}, format="json")
        self.assertEqual(future.status_code, 400)
        bad = self.admin.post("/api/attendance/", {
            "employee": self.emp.pk, "date": str(self.today), "status": "PRESENT",
            "check_in": "10:00", "check_out": "09:00"}, format="json")
        self.assertIn("check_out", bad.data)

    def test_employee_sees_only_own_records_and_cannot_write(self):
        Attendance.objects.create(employee=self.emp, date=self.today, status="PRESENT")
        Attendance.objects.create(employee=self.other, date=self.today, status="ABSENT")
        client = client_for(self.emp.user)
        self.assertEqual(client.get("/api/attendance/").data["count"], 1)
        res = client.post("/api/attendance/", {"employee": self.emp.pk, "date": str(self.today - timedelta(days=1)),
                                               "status": "PRESENT"}, format="json")
        self.assertEqual(res.status_code, 403)

    def test_check_in_and_out(self):
        client = client_for(self.emp.user)
        self.assertEqual(client.post("/api/attendance/check-out/").status_code, 400)
        self.assertEqual(client.post("/api/attendance/check-in/").status_code, 201)
        self.assertEqual(client.post("/api/attendance/check-in/").status_code, 400)
        record = Attendance.objects.get(employee=self.emp, date=self.today)
        record.check_in = time(0, 0, 1)  # make sure "now" is later than the check-in
        record.save()
        self.assertEqual(client.post("/api/attendance/check-out/").status_code, 200)
