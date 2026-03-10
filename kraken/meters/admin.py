from django.contrib import admin

from .models import Meter, MeterReading


class MeterReadingInline(admin.TabularInline):
    model = MeterReading
    extra = 0
    readonly_fields = ('submitted_at', 'status', 'rejection_reason')
    fields = ('reading_value', 'read_at', 'source', 'status', 'rejection_reason', 'submitted_at')


@admin.register(Meter)
class MeterAdmin(admin.ModelAdmin):
    list_display = ('mpan_mprn', 'serial_number', 'fuel_type', 'customer', 'is_smart', 'is_active')
    list_filter = ('fuel_type', 'is_smart', 'is_active')
    search_fields = ('mpan_mprn', 'serial_number', 'customer__account_number')
    inlines = [MeterReadingInline]


@admin.register(MeterReading)
class MeterReadingAdmin(admin.ModelAdmin):
    list_display = ('meter', 'reading_value', 'read_at', 'source', 'status', 'submitted_at')
    list_filter = ('status', 'source', 'meter__fuel_type')
    search_fields = ('meter__mpan_mprn', 'meter__customer__account_number')
    readonly_fields = ('submitted_at',)

    actions = ['requeue_validation']

    @admin.action(description='Re-queue reading validation')
    def requeue_validation(self, request, queryset):
        from meters.tasks import process_meter_reading
        count = 0
        for reading in queryset.filter(status=MeterReading.STATUS_PENDING):
            process_meter_reading.delay(reading.pk)
            count += 1
        self.message_user(request, f"Queued validation for {count} readings.")
