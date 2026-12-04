from rest_framework import serializers

from apps.employees.models import Employee

from .models import LeaveRequest


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all(), required=False)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_id", read_only=True)
    total_days = serializers.IntegerField(read_only=True)
    reviewed_by_name = serializers.CharField(source="reviewed_by.username", read_only=True, default=None)

    class Meta:
        model = LeaveRequest
        fields = [
            "id", "employee", "employee_name", "employee_code", "leave_type",
            "start_date", "end_date", "total_days", "reason", "status",
            "reviewed_by_name", "reviewed_at", "admin_comment", "created_at",
        ]
        read_only_fields = ["status", "reviewed_at", "admin_comment", "created_at"]

    def validate(self, attrs):
        request = self.context["request"]
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": ["End date cannot be before the start date."]})

        # Employees always apply for themselves; administrators must say who it is for.
        if request.user.role != "ADMIN":
            employee = getattr(request.user, "employee", None)
            if employee is None:
                raise serializers.ValidationError("This account has no employee profile.")
        elif self.instance is not None:
            employee = self.instance.employee
        else:
            employee = attrs.get("employee")
            if employee is None:
                raise serializers.ValidationError({"employee": ["This field is required."]})
        attrs["employee"] = employee

        overlapping = LeaveRequest.objects.filter(
            employee=employee,
            status__in=[LeaveRequest.Status.PENDING, LeaveRequest.Status.APPROVED],
            start_date__lte=end,
            end_date__gte=start,
        )
        if self.instance:
            overlapping = overlapping.exclude(pk=self.instance.pk)
        if overlapping.exists():
            raise serializers.ValidationError("These dates overlap with another pending or approved leave request.")
        return attrs
