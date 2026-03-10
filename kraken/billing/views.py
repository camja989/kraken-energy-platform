from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Bill
from .serializers import BillSerializer, BillSummarySerializer


class BillViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """List and view bills for the authenticated customer."""
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'meter']
    ordering_fields = ['period_end', 'total_amount', 'due_date']
    ordering = ['-period_end']

    def get_serializer_class(self):
        if self.action == 'list':
            return BillSummarySerializer
        return BillSerializer

    def get_queryset(self):
        return Bill.objects.filter(
            customer=self.request.user.profile
        ).select_related('meter').prefetch_related('line_items')
