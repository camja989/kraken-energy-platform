from rest_framework.routers import DefaultRouter

from .views import MeterReadingViewSet, MeterViewSet

router = DefaultRouter()
router.register('meters', MeterViewSet, basename='meter')
router.register('meter-readings', MeterReadingViewSet, basename='meterreading')

urlpatterns = router.urls
