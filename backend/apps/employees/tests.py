from datetime import date

from django.test import TestCase

from apps.accounts.models import User
from apps.common.testing import TEST_PASSWORD, client_for, make_admin, make_department, make_employee
from apps.employees.models import Employee


class EmployeeTests(TestCase):
    def setUp(self):
        self.admin_client = client_for(make_admin())
        self.dept = make_department()

    def payload(self, **over):
        data = {
            "username": "new.person", "password": TEST_PASSWORD, "first_name": "New", "last_name": "Person",
            "email": "new.person@example.com", "phone": "9123456780", "date_of_birth": "1996-04-02",
            "gender": "M", "address": "Chennai", "department": self.dept.pk,
            "designation": "Analyst", "date_of_joining": "2025-02-01",
        }
        data.update(over)
        return data

    def test_admin_creates_employee_with_unique_id_and_login(self):
        res = self.admin_client.post("/api/employees/", self.payload(), format="json")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertRegex(res.data["employee_id"], r"^EMP\d{4}$")
        self.assertNotIn("password", res.data)
        self.assertTrue(User.objects.get(username="new.person").check_password(TEST_PASSWORD))
        second = self.admin_client.post(
            "/api/employees/", self.payload(username="p2", email="p2@example.com"), format="json")
        self.assertNotEqual(second.data["employee_id"], res.data["employee_id"])

    def test_duplicate_email_and_username_rejected(self):
        self.admin_client.post("/api/employees/", self.payload(), format="json")
        res = self.admin_client.post("/api/employees/", self.payload(username="other"), format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("email", res.data)
        res = self.admin_client.post("/api/employees/", self.payload(email="x@example.com"), format="json")
        self.assertIn("username", res.data)

    def test_validation_errors_are_specific(self):
        res = self.admin_client.post(
            "/api/employees/", self.payload(phone="abc", date_of_birth=str(date.today()), password="123"), format="json")
        self.assertEqual(res.status_code, 400)
        for field in ("phone", "date_of_birth", "password"):
            self.assertIn(field, res.data)

    def test_employee_can_only_see_self_and_cannot_write(self):
        mine = make_employee("emp_a", "Mine", "One", self.dept)
        make_employee("emp_b", "Other", "Two", self.dept)
        client = client_for(mine.user)
        listing = client.get("/api/employees/")
        self.assertEqual(listing.data["count"], 1)
        self.assertEqual(client.post("/api/employees/", self.payload(), format="json").status_code, 403)
        self.assertEqual(client.delete(f"/api/employees/{mine.pk}/").status_code, 403)

    def test_update_and_delete(self):
        emp = make_employee("emp_c", department=self.dept)
        res = self.admin_client.patch(f"/api/employees/{emp.pk}/", {"designation": "Lead"}, format="json")
        self.assertEqual(res.data["designation"], "Lead")
        self.assertEqual(self.admin_client.delete(f"/api/employees/{emp.pk}/").status_code, 204)
        self.assertFalse(User.objects.filter(username="emp_c").exists())

    def test_inactive_employee_cannot_login(self):
        emp = make_employee("emp_d", department=self.dept)
        self.admin_client.patch(f"/api/employees/{emp.pk}/", {"status": "INACTIVE"}, format="json")
        from rest_framework.test import APIClient
        res = APIClient().post("/api/auth/login/", {"username": "emp_d", "password": TEST_PASSWORD})
        self.assertEqual(res.status_code, 400)

    def test_search_filter_and_pagination(self):
        other = make_department("Sales")
        for i in range(12):
            make_employee(f"user{i}", f"Person{i}", "Test", self.dept if i % 2 else other)
        page = self.admin_client.get("/api/employees/?page_size=5")
        self.assertEqual(page.data["count"], 12)
        self.assertEqual(len(page.data["results"]), 5)
        self.assertEqual(self.admin_client.get("/api/employees/?search=Person7").data["count"], 1)
        self.assertEqual(self.admin_client.get(f"/api/employees/?department={other.pk}").data["count"], 6)

    def test_department_rules(self):
        dup = self.admin_client.post("/api/departments/", {"name": "engineering"}, format="json")
        self.assertEqual(dup.status_code, 400)
        make_employee("emp_e", department=self.dept)
        blocked = self.admin_client.delete(f"/api/departments/{self.dept.pk}/")
        self.assertEqual(blocked.status_code, 400)
        self.assertIn("still has employees", blocked.data["detail"])
        empty = self.admin_client.post("/api/departments/", {"name": "Legal"}, format="json")
        self.assertEqual(self.admin_client.delete(f"/api/departments/{empty.data['id']}/").status_code, 204)
