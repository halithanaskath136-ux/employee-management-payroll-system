from rest_framework import viewsets

from apps.common.mixins import OwnerScopedMixin
from apps.common.permissions import IsAdminOrReadOnly

from .models import PerformanceReview
from .serializers import PerformanceReviewSerializer


class PerformanceReviewViewSet(OwnerScopedMixin, viewsets.ModelViewSet):
    queryset = PerformanceReview.objects.select_related("employee", "reviewer")
    serializer_class = PerformanceReviewSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["employee", "rating"]
    search_fields = ["employee__first_name", "employee__last_name", "employee__employee_id"]
    ordering_fields = ["period_end", "rating", "created_at"]

    def perform_create(self, serializer):
        serializer.save(reviewer=self.request.user)
