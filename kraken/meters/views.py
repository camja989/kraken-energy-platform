from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import MeterFilter, MeterReadingFilter
from .models import Meter, MeterReading
from .serializers import MeterReadingSerializer, MeterSerializer


class MeterViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """List and retrieve the authenticated customer's meters."""
    serializer_class = MeterSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = MeterFilter

    def get_queryset(self):
        return Meter.objects.filter(customer=self.request.user.profile, is_active=True)


class MeterReadingViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Submit and list meter readings for the authenticated customer."""
    serializer_class = MeterReadingSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = MeterReadingFilter
    ordering_fields = ['read_at', 'submitted_at']
    ordering = ['-read_at']

    def get_queryset(self):
        return MeterReading.objects.filter(
            meter__customer=self.request.user.profile
        ).select_related('meter')

    @action(detail=False, methods=['get'], url_path='usage-summary')
    def usage_summary(self, request):
        """
        Return monthly kWh totals for the last 12 months across all meters.
        Useful for rendering usage charts on the dashboard.
        """
        from django.db.models import Sum
        from django.db.models.functions import TruncMonth

        data = (
            MeterReading.objects
            .filter(
                meter__customer=request.user.profile,
                status=MeterReading.STATUS_VALIDATED,
            )
            .annotate(month=TruncMonth('read_at'))
            .values('month', 'meter__fuel_type')
            .annotate(total_kwh=Sum('reading_value'))
            .order_by('month')
        )
        return Response(list(data))
