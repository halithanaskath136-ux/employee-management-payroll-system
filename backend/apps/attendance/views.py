import django_filters
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.mixins import OwnerScopedMixin
from apps.common.permissions import IsAdminOrReadOnly

from .models import Attendance
from .serializers import AttendanceSerializer


class AttendanceFilter(django_filters.FilterSet):
    date_from = django_filters.DateFilter(field_name="date", lookup_expr="gte")
    date_to = django_filters.DateFilter(field_name="date", lookup_expr="lte")
    month = django_filters.NumberFilter(field_name="date__month")
    year = django_filters.NumberFilter(field_name="date__year")

    class Meta:
        model = Attendance
        fields = ["employee", "status", "date"]


class AttendanceViewSet(OwnerScopedMixin, viewsets.ModelViewSet):
    queryset = Attendance.objects.select_related("employee")
    serializer_class = AttendanceSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_class = AttendanceFilter
    search_fields = ["employee__first_name", "employee__last_name", "employee__employee_id"]
    ordering_fields = ["date", "status", "employee__employee_id"]

    def _own_employee(self, request):
        return getattr(request.user, "employee", None)

    @action(detail=False, methods=["post"], url_path="check-in", permission_classes=[IsAuthenticated])
    def check_in(self, request):
        employee = self._own_employee(request)
        if employee is None:
            return Response({"detail": "Only employees can check in."}, status=status.HTTP_400_BAD_REQUEST)
        now = timezone.localtime()
        record, created = Attendance.objects.get_or_create(
            employee=employee,
            date=now.date(),
            defaults={"status": Attendance.Status.PRESENT, "check_in": now.time().replace(microsecond=0)},
        )
        if not created:
            if record.check_in:
                return Response({"detail": "You have already checked in today."}, status=status.HTTP_400_BAD_REQUEST)
            record.status = Attendance.Status.PRESENT
            record.check_in = now.time().replace(microsecond=0)
            record.save()
        return Response(self.get_serializer(record).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="check-out", permission_classes=[IsAuthenticated])
    def check_out(self, request):
        employee = self._own_employee(request)
        if employee is None:
            return Response({"detail": "Only employees can check out."}, status=status.HTTP_400_BAD_REQUEST)
        now = timezone.localtime()
        record = Attendance.objects.filter(employee=employee, date=now.date()).first()
        if record is None or record.check_in is None:
            return Response({"detail": "Check in first."}, status=status.HTTP_400_BAD_REQUEST)
        if record.check_out is not None:
            return Response({"detail": "You have already checked out today."}, status=status.HTTP_400_BAD_REQUEST)
        out_time = now.time().replace(microsecond=0)
        if out_time <= record.check_in:
            return Response({"detail": "Check-out must be later than check-in."}, status=status.HTTP_400_BAD_REQUEST)
        record.check_out = out_time
        record.save()
        return Response(self.get_serializer(record).data)
