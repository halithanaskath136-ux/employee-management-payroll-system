from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    employee_id = serializers.SerializerMethodField()
    employee_pk = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "full_name", "employee_id", "employee_pk"]

    def _employee(self, user):
        return getattr(user, "employee", None)

    def get_full_name(self, user):
        employee = self._employee(user)
        return employee.full_name if employee else (user.get_full_name() or user.username)

    def get_employee_id(self, user):
        employee = self._employee(user)
        return employee.employee_id if employee else None

    def get_employee_pk(self, user):
        employee = self._employee(user)
        return employee.pk if employee else None


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        validate_password(value, user=self.context["request"].user)
        return value
