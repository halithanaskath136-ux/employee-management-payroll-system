from django.urls import path

from . import views

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("reports/headcount/", views.headcount_report, name="report-headcount"),
    path("reports/attendance/", views.attendance_report, name="report-attendance"),
    path("reports/payroll/", views.payroll_report, name="report-payroll"),
    path("reports/leaves/", views.leave_report, name="report-leaves"),
]
