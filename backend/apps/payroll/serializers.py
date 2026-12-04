from datetime import date

from rest_framework import serializers

from .models import Payroll, SalaryStructure


class SalaryStructureSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_id", read_only=True)
    gross_salary = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = SalaryStructure
        fields = [
            "id", "employee", "employee_name", "employee_code",
            "basic_salary", "hra", "conveyance_allowance", "other_allowances", "gross_salary",
            "pf_percent", "tax_percent", "professional_tax", "other_deductions",
            "effective_from", "updated_at",
        ]
        read_only_fields = ["updated_at"]

    def validate_basic_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError("Basic salary must be greater than zero.")
        return value


class PayrollSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_id", read_only=True)
    department = serializers.CharField(source="employee.department.name", read_only=True)

    class Meta:
        model = Payroll
        fields = "__all__"
        read_only_fields = [f.name for f in Payroll._meta.fields]


class ProcessPayrollSerializer(serializers.Serializer):
    month = serializers.IntegerField(min_value=1, max_value=12)
    year = serializers.IntegerField(min_value=2000, max_value=2100)
    employee_ids = serializers.ListField(child=serializers.IntegerField(), required=False, allow_empty=False)

    def validate(self, attrs):
        today = date.today()
        if (attrs["year"], attrs["month"]) > (today.year, today.month):
            raise serializers.ValidationError("Payroll cannot be processed for a future month.")
        return attrs
