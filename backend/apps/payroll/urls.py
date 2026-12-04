from rest_framework.routers import SimpleRouter

from .views import PayrollViewSet, SalaryStructureViewSet

router = SimpleRouter()
router.register("salary-structures", SalaryStructureViewSet, basename="salary-structure")
router.register("payroll", PayrollViewSet, basename="payroll")
urlpatterns = router.urls
