from django.db import models

from accounts.models import CustomerProfile
from meters.models import Meter


class Bill(models.Model):
    STATUS_PENDING = 'PENDING'
    STATUS_ISSUED = 'ISSUED'
    STATUS_PAID = 'PAID'
    STATUS_OVERDUE = 'OVERDUE'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending generation'),
        (STATUS_ISSUED, 'Issued'),
        (STATUS_PAID, 'Paid'),
        (STATUS_OVERDUE, 'Overdue'),
    ]

    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE, related_name='bills')
    meter = models.ForeignKey(Meter, on_delete=models.PROTECT)
    period_start = models.DateField()
    period_end = models.DateField()
    issued_at = models.DateTimeField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default='NZD')

    class Meta:
        ordering = ['-period_end']
        constraints = [
            models.UniqueConstraint(
                fields=['meter', 'period_start', 'period_end'],
                name='unique_bill_per_meter_per_period',
            )
        ]

    def __str__(self):
        return (
            f"Bill #{self.pk} — {self.customer} ({self.period_start} → {self.period_end}) "
            f"{self.currency} {self.total_amount}"
        )


class BillLineItem(models.Model):
    ITEM_ENERGY = 'ENERGY'
    ITEM_STANDING_CHARGE = 'STANDING_CHARGE'
    ITEM_CREDIT = 'CREDIT'
    ITEM_VAT = 'GST'
    ITEM_TYPE_CHOICES = [
        (ITEM_ENERGY, 'Energy consumption'),
        (ITEM_STANDING_CHARGE, 'Standing / daily charge'),
        (ITEM_CREDIT, 'Credit / discount'),
        (ITEM_VAT, 'GST (15%)'),
    ]

    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name='line_items')
    description = models.CharField(max_length=255)
    item_type = models.CharField(max_length=20, choices=ITEM_TYPE_CHOICES)
    quantity = models.DecimalField(max_digits=10, decimal_places=3)
    unit_rate = models.DecimalField(max_digits=10, decimal_places=5)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['item_type']

    def __str__(self):
        return f"{self.description}: {self.amount}"
