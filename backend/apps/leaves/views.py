from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.attendance.models import Attendance
from apps.common.dates import weekdays_between
from apps.common.mixins import OwnerScopedMixin
from apps.common.permissions import IsAdminRole

from .models import LeaveRequest
from .serializers import LeaveRequestSerializer


class LeaveRequestViewSet(OwnerScopedMixin, viewsets.ModelViewSet):
    queryset = LeaveRequest.objects.select_related("employee", "reviewed_by")
    serializer_class = LeaveRequestSerializer
    filterset_fields = ["status", "leave_type", "employee"]
    search_fields = ["employee__first_name", "employee__last_name", "employee__employee_id", "reason"]
    ordering_fields = ["created_at", "start_date", "status"]

    def perform_update(self, serializer):
        if serializer.instance.status != LeaveRequest.Status.PENDING:
            raise ValidationError({"detail": "Only pending requests can be edited."})
        serializer.save()

    def perform_destroy(self, instance):
        if instance.status != LeaveRequest.Status.PENDING:
            raise ValidationError({"detail": "Only pending requests can be cancelled."})
        instance.delete()

    def _review(self, request, new_status):
        leave = self.get_object()
        if leave.status != LeaveRequest.Status.PENDING:
            return Response({"detail": "This request has already been reviewed."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            leave.status = new_status
            leave.reviewed_by = request.user
            leave.reviewed_at = timezone.now()
            leave.admin_comment = str(request.data.get("admin_comment", ""))[:255]
            leave.save()
            if new_status == LeaveRequest.Status.APPROVED:
                # Show the approved days as "On leave" in the attendance register.
                for day in weekdays_between(leave.start_date, leave.end_date):
                    Attendance.objects.update_or_create(
                        employee=leave.employee,
                        date=day,
                        defaults={
                            "status": Attendance.Status.ON_LEAVE,
                            "check_in": None,
                            "check_out": None,
                            "notes": f"{leave.get_leave_type_display()}",
                        },
                    )
        return Response(self.get_serializer(leave).data)

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def approve(self, request, pk=None):
        return self._review(request, LeaveRequest.Status.APPROVED)

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def reject(self, request, pk=None):
        return self._review(request, LeaveRequest.Status.REJECTED)
