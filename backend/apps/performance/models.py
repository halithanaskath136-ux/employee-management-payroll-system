from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class PerformanceReview(models.Model):
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    period_start = models.DateField()
    period_end = models.DateField()
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    strengths = models.TextField(blank=True)
    areas_to_improve = models.TextField(blank=True)
    goals = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-period_end", "-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(period_end__gte=models.F("period_start")), name="review_end_after_start")
        ]

    def __str__(self):
        return f"{self.employee.employee_id} {self.period_start}..{self.period_end} ({self.rating}/5)"
