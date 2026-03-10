from django_filters import rest_framework as filters

from .models import Meter, MeterReading


class MeterFilter(filters.FilterSet):
    fuel_type = filters.ChoiceFilter(choices=Meter.FUEL_CHOICES)
    is_smart = filters.BooleanFilter()

    class Meta:
        model = Meter
        fields = ['fuel_type', 'is_smart', 'is_active']


class MeterReadingFilter(filters.FilterSet):
    meter = filters.NumberFilter(field_name='meter__id')
    status = filters.ChoiceFilter(choices=MeterReading.STATUS_CHOICES)
    read_after = filters.DateTimeFilter(field_name='read_at', lookup_expr='gte')
    read_before = filters.DateTimeFilter(field_name='read_at', lookup_expr='lte')

    class Meta:
        model = MeterReading
        fields = ['meter', 'status', 'source']
