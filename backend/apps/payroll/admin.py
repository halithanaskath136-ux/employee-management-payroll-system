from django.contrib import admin

from .models import Payroll, SalaryStructure

admin.site.register(SalaryStructure)


@admin.register(Payroll)
class PayrollAdmin(admin.ModelAdmin):
    list_display = ("employee", "month", "year", "net_salary", "status")
    list_filter = ("year", "month", "status")
