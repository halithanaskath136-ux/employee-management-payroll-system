from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/", include("apps.employees.urls")),
    path("api/", include("apps.attendance.urls")),
    path("api/", include("apps.leaves.urls")),
    path("api/", include("apps.payroll.urls")),
    path("api/", include("apps.performance.urls")),
    path("api/", include("apps.reports.urls")),
]
