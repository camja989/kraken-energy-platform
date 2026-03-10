from rest_framework import mixins, permissions, viewsets

from .models import Agreement, Tariff
from .serializers import AgreementSerializer, TariffSerializer


class TariffViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Browse available energy tariffs (public read-only)."""
    serializer_class = TariffSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['tariff_type', 'fuel_type', 'is_active']

    def get_queryset(self):
        return Tariff.objects.filter(is_active=True)


class AgreementViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """List the current user's meter-tariff agreements."""
    serializer_class = AgreementSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Agreement.objects.filter(
            meter__customer=self.request.user.profile
        ).select_related('tariff', 'meter')
