"""Small helpers shared by the automated tests."""
from datetime import date

from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.employees.models import Department, Employee

TEST_PASSWORD = "Str0ng-Test-Pass!"


def make_admin(username="admin1"):
    return User.objects.create_user(username=username, password=TEST_PASSWORD, role=User.Role.ADMIN, is_staff=True)


def make_department(name="Engineering"):
    return Department.objects.get_or_create(name=name)[0]


def make_employee(username="emp1", first="Asha", last="Kumar", department=None, joined=date(2024, 1, 1)):
    department = department or make_department()
    user = User.objects.create_user(
        username=username, password=TEST_PASSWORD, email=f"{username}@example.com", role=User.Role.EMPLOYEE
    )
    return Employee.objects.create(
        user=user,
        first_name=first,
        last_name=last,
        email=f"{username}@example.com",
        phone="9876543210",
        date_of_birth=date(1995, 5, 20),
        gender="F",
        address="Chennai",
        department=department,
        designation="Developer",
        date_of_joining=joined,
    )


def client_for(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client
