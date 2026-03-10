from rest_framework import serializers

from .models import Agreement, Tariff, TrackerRate


class TrackerRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrackerRate
        fields = ['valid_from', 'valid_to', 'unit_rate']


class TariffSerializer(serializers.ModelSerializer):
    # Include upcoming tracker rates (next 48 half-hour slots) if applicable
    upcoming_rates = serializers.SerializerMethodField()

    class Meta:
        model = Tariff
        fields = [
            'id', 'name', 'tariff_type', 'fuel_type',
            'unit_rate', 'standing_charge',
            'valid_from', 'valid_to', 'is_active',
            'upcoming_rates',
        ]

    def get_upcoming_rates(self, obj):
        from django.utils import timezone
        if obj.tariff_type != Tariff.TARIFF_TRACKER:
            return []
        rates = obj.tracker_rates.filter(valid_from__gte=timezone.now()).order_by('valid_from')[:48]
        return TrackerRateSerializer(rates, many=True).data


class AgreementSerializer(serializers.ModelSerializer):
    tariff_name = serializers.CharField(source='tariff.name', read_only=True)
    tariff_type = serializers.CharField(source='tariff.tariff_type', read_only=True)

    class Meta:
        model = Agreement
        fields = ['id', 'meter', 'tariff', 'tariff_name', 'tariff_type', 'valid_from', 'valid_to', 'is_active']
        read_only_fields = ['id']
