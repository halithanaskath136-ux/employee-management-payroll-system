from django.contrib import admin

from .models import Department, Employee

admin.site.register(Department)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("employee_id", "first_name", "last_name", "department", "status")
    search_fields = ("employee_id", "first_name", "last_name", "email")
