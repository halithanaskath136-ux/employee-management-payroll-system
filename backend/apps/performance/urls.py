from rest_framework.routers import SimpleRouter

from .views import PerformanceReviewViewSet

router = SimpleRouter()
router.register("performance-reviews", PerformanceReviewViewSet, basename="performance-review")
urlpatterns = router.urls
