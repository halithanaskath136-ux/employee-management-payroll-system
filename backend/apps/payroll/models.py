from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

MONEY = {"max_digits": 12, "decimal_places": 2, "validators": [MinValueValidator(Decimal("0"))]}


class SalaryStructure(models.Model):
    """Monthly salary components and configurable deductions for one employee."""

    employee = models.OneToOneField("employees.Employee", on_delete=models.CASCADE, related_name="salary_structure")
    basic_salary = models.DecimalField(**MONEY)
    hra = models.DecimalField("House rent allowance", default=0, **MONEY)
    conveyance_allowance = models.DecimalField(default=0, **MONEY)
    other_allowances = models.DecimalField(default=0, **MONEY)
    # Deductions
    pf_percent = models.DecimalField(
        "Provident fund % of basic", max_digits=5, decimal_places=2, default=12,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )
    tax_percent = models.DecimalField(
        "Income tax % of gross", max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )
    professional_tax = models.DecimalField(default=0, **MONEY)
    other_deductions = models.DecimalField(default=0, **MONEY)
    effective_from = models.DateField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["employee__employee_id"]

    @property
    def gross_salary(self):
        return self.basic_salary + self.hra + self.conveyance_allowance + self.other_allowances

    def __str__(self):
        return f"Salary structure of {self.employee.employee_id}"


class Payroll(models.Model):
    """One calculated month of pay for one employee (the numbers are frozen when generated)."""

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PAID = "PAID", "Paid"

    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="payrolls")
    month = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    year = models.PositiveSmallIntegerField(validators=[MinValueValidator(2000), MaxValueValidator(2100)])
    working_days = models.PositiveSmallIntegerField()
    unpaid_days = models.DecimalField(max_digits=5, decimal_places=1, default=0)

    basic_salary = models.DecimalField(**MONEY)
    hra = models.DecimalField(**MONEY)
    conveyance_allowance = models.DecimalField(**MONEY)
    other_allowances = models.DecimalField(**MONEY)
    gross_earnings = models.DecimalField(**MONEY)

    pf_deduction = models.DecimalField(**MONEY)
    tax_deduction = models.DecimalField(**MONEY)
    professional_tax = models.DecimalField(**MONEY)
    other_deductions = models.DecimalField(**MONEY)
    absence_deduction = models.DecimalField(**MONEY)
    total_deductions = models.DecimalField(**MONEY)
    net_salary = models.DecimalField(**MONEY)

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    generated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-year", "-month", "employee__employee_id"]
        constraints = [
            models.UniqueConstraint(fields=["employee", "month", "year"], name="unique_payroll_per_employee_month")
        ]

    def __str__(self):
        return f"{self.employee.employee_id} {self.year}-{self.month:02d}"
