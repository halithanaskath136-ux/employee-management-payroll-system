from django.db.models import Count, ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.mixins import OwnerScopedMixin
from apps.common.permissions import IsAdminOrReadOnly

from .models import Department, Employee
from .serializers import DepartmentSerializer, EmployeeSerializer


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.annotate(employee_count=Count("employees"))
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "employee_count", "created_at"]

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "This department still has employees. Move them to another department first."},
                status=status.HTTP_400_BAD_REQUEST,
            )


class EmployeeViewSet(OwnerScopedMixin, viewsets.ModelViewSet):
    owner_field = "user"
    queryset = Employee.objects.select_related("user", "department")
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["department", "status", "gender"]
    search_fields = ["employee_id", "first_name", "last_name", "email", "designation"]
    ordering_fields = ["employee_id", "first_name", "date_of_joining", "designation"]

    def perform_destroy(self, instance):
        # Deleting the login account cascades to the employee and all their records.
        instance.user.delete()

    @action(detail=False, methods=["get"])
    def me(self, request):
        employee = getattr(request.user, "employee", None)
        if employee is None:
            return Response({"detail": "This account has no employee profile."}, status=status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(employee).data)
