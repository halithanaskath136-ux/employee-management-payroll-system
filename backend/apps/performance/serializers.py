from rest_framework import serializers

from .models import PerformanceReview


class PerformanceReviewSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_id", read_only=True)
    reviewer_name = serializers.CharField(source="reviewer.username", read_only=True, default=None)

    class Meta:
        model = PerformanceReview
        fields = [
            "id", "employee", "employee_name", "employee_code", "reviewer_name",
            "period_start", "period_end", "rating", "strengths", "areas_to_improve", "goals", "created_at",
        ]
        read_only_fields = ["created_at"]

    def validate(self, attrs):
        start = attrs.get("period_start", getattr(self.instance, "period_start", None))
        end = attrs.get("period_end", getattr(self.instance, "period_end", None))
        if start and end and end < start:
            raise serializers.ValidationError({"period_end": ["Period end cannot be before period start."]})
        return attrs
