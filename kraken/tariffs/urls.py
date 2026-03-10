from rest_framework.routers import DefaultRouter

from .views import AgreementViewSet, TariffViewSet

router = DefaultRouter()
router.register('tariffs', TariffViewSet, basename='tariff')
router.register('agreements', AgreementViewSet, basename='agreement')

urlpatterns = router.urls
