from django.test import TestCase

from apps.common.testing import client_for, make_admin, make_employee


class PerformanceTests(TestCase):
    def setUp(self):
        self.admin_user = make_admin()
        self.admin = client_for(self.admin_user)
        self.emp = make_employee("emp1")
        self.other = make_employee("emp2", "Ravi", "S")

    def body(self, **over):
        data = {"employee": self.emp.pk, "period_start": "2026-01-01", "period_end": "2026-06-30",
                "rating": 4, "strengths": "Good", "goals": "Grow"}
        data.update(over)
        return data

    def test_admin_creates_review_and_reviewer_is_recorded(self):
        res = self.admin.post("/api/performance-reviews/", self.body(), format="json")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["reviewer_name"], self.admin_user.username)

    def test_rating_and_period_validation(self):
        self.assertIn("rating", self.admin.post("/api/performance-reviews/", self.body(rating=6), format="json").data)
        self.assertIn("rating", self.admin.post("/api/performance-reviews/", self.body(rating=0), format="json").data)
        bad = self.admin.post("/api/performance-reviews/", self.body(period_end="2025-12-31"), format="json")
        self.assertIn("period_end", bad.data)

    def test_employee_sees_only_own_reviews_and_cannot_write(self):
        self.admin.post("/api/performance-reviews/", self.body(), format="json")
        self.admin.post("/api/performance-reviews/", self.body(employee=self.other.pk), format="json")
        client = client_for(self.emp.user)
        self.assertEqual(client.get("/api/performance-reviews/").data["count"], 1)
        self.assertEqual(client.post("/api/performance-reviews/", self.body(), format="json").status_code, 403)
