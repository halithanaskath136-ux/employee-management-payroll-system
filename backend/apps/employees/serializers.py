import re
from datetime import date

from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework.authtoken.models import Token

from apps.accounts.models import User

from .models import Department, Employee


class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Department
        fields = ["id", "name", "description", "employee_count", "created_at"]
        read_only_fields = ["created_at"]

    def validate_name(self, value):
        value = value.strip()
        qs = Department.objects.filter(name__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A department with this name already exists.")
        return value


class EmployeeSerializer(serializers.ModelSerializer):
    # Write-only login details, used when an administrator registers an employee.
    username = serializers.CharField(write_only=True, required=False, max_length=150)
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)
    login_username = serializers.CharField(source="user.username", read_only=True)
    full_name = serializers.CharField(read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Employee
        fields = [
            "id", "employee_id", "username", "password", "login_username",
            "first_name", "last_name", "full_name", "email", "phone",
            "date_of_birth", "gender", "address",
            "department", "department_name", "designation",
            "date_of_joining", "status", "created_at",
        ]
        read_only_fields = ["employee_id", "created_at"]

    def validate_username(self, value):
        if self.instance:  # username cannot be changed after registration
            return value
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_email(self, value):
        value = value.lower()
        qs = Employee.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("An employee with this email already exists.")
        return value

    def validate_phone(self, value):
        if not re.fullmatch(r"\+?[0-9 \-]{7,15}", value):
            raise serializers.ValidationError("Enter a valid phone number (7-15 digits, optional +).")
        return value

    def validate_date_of_birth(self, value):
        today = date.today()
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        if age < 18:
            raise serializers.ValidationError("Employee must be at least 18 years old.")
        return value

    def validate(self, attrs):
        if self.instance is None:
            errors = {}
            if not attrs.get("username"):
                errors["username"] = ["This field is required."]
            if not attrs.get("password"):
                errors["password"] = ["This field is required."]
            if errors:
                raise serializers.ValidationError(errors)
        else:
            attrs.pop("username", None)
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        username = validated_data.pop("username")
        password = validated_data.pop("password")
        user = User.objects.create_user(
            username=username,
            password=password,
            email=validated_data["email"],
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
            role=User.Role.EMPLOYEE,
            is_active=validated_data.get("status", Employee.Status.ACTIVE) == Employee.Status.ACTIVE,
        )
        return Employee.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        employee = super().update(instance, validated_data)
        user = employee.user
        user.first_name = employee.first_name
        user.last_name = employee.last_name
        user.email = employee.email
        user.is_active = employee.status == Employee.Status.ACTIVE
        if password:
            user.set_password(password)
            Token.objects.filter(user=user).delete()  # force re-login
        user.save()
        return employee
