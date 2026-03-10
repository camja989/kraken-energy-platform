from rest_framework import serializers

from .models import Meter, MeterReading


class MeterSerializer(serializers.ModelSerializer):
    latest_reading_value = serializers.DecimalField(
        source='latest_reading.reading_value',
        max_digits=10, decimal_places=3,
        read_only=True, allow_null=True,
    )
    latest_reading_date = serializers.DateTimeField(
        source='latest_reading.read_at', read_only=True, allow_null=True,
    )

    class Meta:
        model = Meter
        fields = [
            'id', 'mpan_mprn', 'serial_number', 'fuel_type', 'is_smart',
            'installed_at', 'is_active', 'latest_reading_value', 'latest_reading_date',
        ]
        read_only_fields = ['id']


class MeterReadingSerializer(serializers.ModelSerializer):
    consumption_kwh = serializers.DecimalField(
        source='consumption_since_previous',
        max_digits=10, decimal_places=3,
        read_only=True, allow_null=True,
    )

    class Meta:
        model = MeterReading
        fields = [
            'id', 'meter', 'reading_value', 'read_at', 'submitted_at',
            'source', 'status', 'rejection_reason', 'consumption_kwh',
        ]
        read_only_fields = ['id', 'submitted_at', 'status', 'rejection_reason']

    def validate(self, data):
        request = self.context['request']
        meter = data.get('meter') or self.instance.meter
        # Customers can only submit readings for their own meters
        if meter.customer.user != request.user:
            raise serializers.ValidationError("You do not own this meter.")
        return data
