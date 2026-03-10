from django.contrib import admin

from .models import Agreement, Tariff, TrackerRate


class TrackerRateInline(admin.TabularInline):
    model = TrackerRate
    extra = 0
    fields = ('valid_from', 'valid_to', 'unit_rate')


@admin.register(Tariff)
class TariffAdmin(admin.ModelAdmin):
    list_display = ('name', 'tariff_type', 'fuel_type', 'unit_rate', 'standing_charge', 'is_active')
    list_filter = ('tariff_type', 'fuel_type', 'is_active')
    search_fields = ('name',)
    inlines = [TrackerRateInline]


@admin.register(Agreement)
class AgreementAdmin(admin.ModelAdmin):
    list_display = ('meter', 'tariff', 'valid_from', 'valid_to', 'is_active')
    list_filter = ('tariff__tariff_type', 'tariff__fuel_type')
    search_fields = ('meter__mpan_mprn', 'meter__customer__account_number')
