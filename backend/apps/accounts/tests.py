from django.test import TestCase
from rest_framework.test import APIClient

from apps.common.testing import TEST_PASSWORD, client_for, make_admin, make_employee


class AuthTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.employee = make_employee()

    def test_login_returns_token_and_role(self):
        res = APIClient().post("/api/auth/login/", {"username": "admin1", "password": TEST_PASSWORD})
        self.assertEqual(res.status_code, 200)
        self.assertIn("token", res.data)
        self.assertEqual(res.data["user"]["role"], "ADMIN")

    def test_wrong_password_rejected_with_generic_message(self):
        res = APIClient().post("/api/auth/login/", {"username": "admin1", "password": "nope"})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.data["detail"], "Invalid username or password.")

    def test_logout_invalidates_token(self):
        client = APIClient()
        token = client.post("/api/auth/login/", {"username": "emp1", "password": TEST_PASSWORD}).data["token"]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(client.get("/api/auth/me/").status_code, 200)
        self.assertEqual(client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(client.get("/api/auth/me/").status_code, 401)

    def test_anonymous_cannot_read_api(self):
        self.assertEqual(APIClient().get("/api/employees/").status_code, 401)

    def test_change_password_checks_old_password(self):
        client = client_for(self.employee.user)
        bad = client.post("/api/auth/change-password/", {"old_password": "wrong", "new_password": "Another-Str0ng-1"})
        self.assertEqual(bad.status_code, 400)
        ok = client.post("/api/auth/change-password/", {"old_password": TEST_PASSWORD, "new_password": "Another-Str0ng-1"})
        self.assertEqual(ok.status_code, 200)
