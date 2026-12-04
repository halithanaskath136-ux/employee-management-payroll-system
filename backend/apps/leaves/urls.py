from rest_framework.routers import SimpleRouter

from .views import LeaveRequestViewSet

router = SimpleRouter()
router.register("leaves", LeaveRequestViewSet, basename="leave")
urlpatterns = router.urls
