from django.http import HttpResponse
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.mixins import OwnerScopedMixin
from apps.common.permissions import IsAdminOrReadOnly, is_admin
from apps.employees.models import Employee

from .models import Payroll, SalaryStructure
from .payslip import build_payslip_pdf
from .serializers import PayrollSerializer, ProcessPayrollSerializer, SalaryStructureSerializer
from .services import process_month


class SalaryStructureViewSet(OwnerScopedMixin, viewsets.ModelViewSet):
    queryset = SalaryStructure.objects.select_related("employee")
    serializer_class = SalaryStructureSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["employee"]
    search_fields = ["employee__first_name", "employee__last_name", "employee__employee_id"]
    ordering_fields = ["basic_salary", "effective_from", "employee__employee_id"]


class PayrollViewSet(OwnerScopedMixin, mixins.DestroyModelMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Payroll.objects.select_related("employee", "employee__department")
    serializer_class = PayrollSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["employee", "month", "year", "status", "employee__department"]
    search_fields = ["employee__first_name", "employee__last_name", "employee__employee_id"]
    ordering_fields = ["year", "month", "net_salary", "employee__employee_id"]

    def get_queryset(self):
        queryset = super().get_queryset()
        # Employees only see payslips that have actually been paid.
        if not is_admin(self.request.user):
            queryset = queryset.filter(status=Payroll.Status.PAID)
        return queryset

    def perform_destroy(self, instance):
        if instance.status == Payroll.Status.PAID:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"detail": "A paid payroll record cannot be deleted."})
        instance.delete()

    @action(detail=False, methods=["post"])
    def process(self, request):
        serializer = ProcessPayrollSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        employees = Employee.objects.filter(status=Employee.Status.ACTIVE).select_related("salary_structure", "department")
        if data.get("employee_ids"):
            employees = employees.filter(pk__in=data["employee_ids"])
        summary = process_month(employees, data["month"], data["year"])
        return Response(summary, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="mark-paid")
    def mark_paid(self, request, pk=None):
        payroll = self.get_object()
        if payroll.status == Payroll.Status.PAID:
            return Response({"detail": "Already marked as paid."}, status=status.HTTP_400_BAD_REQUEST)
        payroll.status = Payroll.Status.PAID
        payroll.paid_at = timezone.now()
        payroll.save()
        return Response(self.get_serializer(payroll).data)

    @action(detail=True, methods=["get"])
    def payslip(self, request, pk=None):
        payroll = self.get_object()
        pdf = build_payslip_pdf(payroll)
        filename = f"payslip_{payroll.employee.employee_id}_{payroll.year}-{payroll.month:02d}.pdf"
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
