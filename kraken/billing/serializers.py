from rest_framework import serializers

from .models import Bill, BillLineItem


class BillLineItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillLineItem
        fields = ['id', 'description', 'item_type', 'quantity', 'unit_rate', 'amount']


class BillSerializer(serializers.ModelSerializer):
    line_items = BillLineItemSerializer(many=True, read_only=True)
    meter_mpan = serializers.CharField(source='meter.mpan_mprn', read_only=True)
    fuel_type = serializers.CharField(source='meter.fuel_type', read_only=True)

    class Meta:
        model = Bill
        fields = [
            'id', 'meter', 'meter_mpan', 'fuel_type',
            'period_start', 'period_end', 'issued_at', 'due_date',
            'status', 'total_amount', 'currency', 'line_items',
        ]


class BillSummarySerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing bills without embedding line items."""
    meter_mpan = serializers.CharField(source='meter.mpan_mprn', read_only=True)

    class Meta:
        model = Bill
        fields = [
            'id', 'meter_mpan', 'period_start', 'period_end',
            'total_amount', 'currency', 'status', 'due_date',
        ]
