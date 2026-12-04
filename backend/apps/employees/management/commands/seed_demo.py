"""
Fill the database with demo data so every screen has something to show.

    python manage.py seed_demo --password "<choose-a-password>"

If --password is omitted, the SEED_PASSWORD environment variable is used;
if that is missing too, a random password is generated and printed once.
"""
import os
import random
import secrets
from datetime import date, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.attendance.models import Attendance
from apps.common.dates import weekdays_between
from apps.employees.models import Department, Employee
from apps.leaves.models import LeaveRequest
from apps.payroll.models import Payroll, SalaryStructure
from apps.payroll.services import process_month
from apps.performance.models import PerformanceReview

PEOPLE = [
    ("arun.kumar", "Arun", "Kumar", "M", "Engineering", "Senior Developer", 85000),
    ("priya.raman", "Priya", "Raman", "F", "Engineering", "Developer", 62000),
    ("karthik.s", "Karthik", "Subramanian", "M", "Engineering", "QA Engineer", 52000),
    ("divya.m", "Divya", "Menon", "F", "Human Resources", "HR Executive", 48000),
    ("suresh.babu", "Suresh", "Babu", "M", "Finance", "Accountant", 55000),
    ("meena.k", "Meena", "Krishnan", "F", "Finance", "Finance Manager", 90000),
    ("rahul.nair", "Rahul", "Nair", "M", "Sales", "Sales Executive", 45000),
    ("lakshmi.p", "Lakshmi", "Prakash", "F", "Sales", "Sales Manager", 78000),
]


class Command(BaseCommand):
    help = "Create demo departments, employees, attendance, leaves, salaries, payroll and reviews."

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Password for the demo admin and all demo employees.")

    @transaction.atomic
    def handle(self, *args, **options):
        if Employee.objects.exists():
            raise CommandError("Employees already exist - refusing to seed a non-empty database.")
        password = options["password"] or os.environ.get("SEED_PASSWORD")
        generated = False
        if not password:
            password = secrets.token_urlsafe(12)
            generated = True

        rng = random.Random(42)
        today = timezone.localdate()

        admin = User.objects.filter(username="admin").first()
        if admin is None:
            admin = User.objects.create_user(
                username="admin", email="admin@example.com", password=password,
                role=User.Role.ADMIN, is_staff=True, is_superuser=True,
            )

        departments = {n: Department.objects.create(name=n, description=f"{n} team")
                       for n in ["Engineering", "Human Resources", "Finance", "Sales"]}

        employees = []
        for i, (username, first, last, gender, dept, title, basic) in enumerate(PEOPLE):
            user = User.objects.create_user(
                username=username, email=f"{username}@example.com", password=password,
                first_name=first, last_name=last, role=User.Role.EMPLOYEE,
            )
            employee = Employee.objects.create(
                user=user, first_name=first, last_name=last, email=f"{username}@example.com",
                phone=f"98400{10000 + i}", date_of_birth=date(1988 + i % 8, 1 + i, 10 + i), gender=gender,
                address="Chennai, Tamil Nadu", department=departments[dept], designation=title,
                date_of_joining=date(2023, 1 + i, 1),
            )
            SalaryStructure.objects.create(
                employee=employee, basic_salary=basic, hra=basic * 0.4, conveyance_allowance=1600,
                other_allowances=2000, pf_percent=12, tax_percent=5 if basic > 60000 else 0,
                professional_tax=200, other_deductions=0, effective_from=date(2024, 4, 1),
            )
            employees.append(employee)

        # Attendance for the last ~45 days (weekdays only, up to yesterday).
        for employee in employees:
            for day in weekdays_between(today - timedelta(days=45), today - timedelta(days=1)):
                roll = rng.random()
                if roll < 0.90:
                    Attendance.objects.create(employee=employee, date=day, status="PRESENT",
                                              check_in="09:%02d" % rng.randint(0, 30), check_out="18:%02d" % rng.randint(0, 30))
                elif roll < 0.95:
                    Attendance.objects.create(employee=employee, date=day, status="HALF_DAY", check_in="09:30", check_out="13:30")
                else:
                    Attendance.objects.create(employee=employee, date=day, status="ABSENT")

        # A few leave requests in different states.
        LeaveRequest.objects.create(employee=employees[0], leave_type="ANNUAL", start_date=today + timedelta(days=10),
                                    end_date=today + timedelta(days=12), reason="Family function")
        LeaveRequest.objects.create(employee=employees[1], leave_type="SICK", start_date=today + timedelta(days=3),
                                    end_date=today + timedelta(days=3), reason="Fever")
        LeaveRequest.objects.create(employee=employees[2], leave_type="CASUAL", start_date=today - timedelta(days=60),
                                    end_date=today - timedelta(days=59), reason="Personal work",
                                    status="APPROVED", reviewed_by=admin, reviewed_at=timezone.now())

        # Payroll for last month, marked as paid so employees can download payslips.
        last_month_end = today.replace(day=1) - timedelta(days=1)
        process_month(Employee.objects.select_related("salary_structure"), last_month_end.month, last_month_end.year)
        Payroll.objects.filter(month=last_month_end.month, year=last_month_end.year).update(
            status=Payroll.Status.PAID, paid_at=timezone.now())

        for employee in employees:
            PerformanceReview.objects.create(
                employee=employee, reviewer=admin, period_start=date(today.year, 1, 1), period_end=date(today.year, 6, 30),
                rating=rng.randint(3, 5), strengths="Reliable, communicates clearly.",
                areas_to_improve="Share knowledge with the wider team.", goals="Lead one improvement project next half-year.",
            )

        self.stdout.write(self.style.SUCCESS("Demo data created."))
        self.stdout.write("Admin login: username 'admin'. Employee logins: " + ", ".join(p[0] for p in PEOPLE[:3]) + ", ...")
        if generated:
            self.stdout.write(f"Generated password (shown once): {password}")
