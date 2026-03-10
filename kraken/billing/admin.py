from django.contrib import admin

from .models import Bill, BillLineItem


class BillLineItemInline(admin.TabularInline):
    model = BillLineItem
    extra = 0
    readonly_fields = ('description', 'item_type', 'quantity', 'unit_rate', 'amount')


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ('pk', 'customer', 'meter', 'period_start', 'period_end', 'total_amount', 'status')
    list_filter = ('status', 'currency')
    search_fields = ('customer__account_number', 'meter__mpan_mprn')
    readonly_fields = ('issued_at', 'total_amount')
    inlines = [BillLineItemInline]

    actions = ['mark_paid']

    @admin.action(description='Mark selected bills as Paid')
    def mark_paid(self, request, queryset):
        count = queryset.filter(status=Bill.STATUS_ISSUED).update(status=Bill.STATUS_PAID)
        self.message_user(request, f"Marked {count} bills as paid.")
