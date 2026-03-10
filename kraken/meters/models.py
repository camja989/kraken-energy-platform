from django.db import models

from accounts.models import CustomerProfile
from meters.validators import validate_mpan, validate_mprn, validate_reading_not_in_future


class Meter(models.Model):
    FUEL_ELECTRICITY = 'ELEC'
    FUEL_GAS = 'GAS'
    FUEL_CHOICES = [
        (FUEL_ELECTRICITY, 'Electricity'),
        (FUEL_GAS, 'Gas'),
    ]

    customer = models.ForeignKey(
        CustomerProfile, on_delete=models.CASCADE, related_name='meters'
    )
    # MPAN for electricity (up to 21 digits), MPRN for gas (up to 10 digits)
    mpan_mprn = models.CharField(max_length=21, unique=True)
    serial_number = models.CharField(max_length=50, unique=True)
    fuel_type = models.CharField(max_length=4, choices=FUEL_CHOICES)
    is_smart = models.BooleanField(
        default=False,
        help_text="Smart meters support half-hourly interval data.",
    )
    installed_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['customer', 'fuel_type']

    def __str__(self):
        return f"{self.get_fuel_type_display()} meter {self.mpan_mprn} ({self.customer})"

    def clean(self):
        if self.fuel_type == self.FUEL_ELECTRICITY:
            validate_mpan(self.mpan_mprn)
        elif self.fuel_type == self.FUEL_GAS:
            validate_mprn(self.mpan_mprn)

    @property
    def latest_reading(self):
        return self.readings.filter(status=MeterReading.STATUS_VALIDATED).order_by('-read_at').first()


class MeterReading(models.Model):
    STATUS_PENDING = 'PENDING'
    STATUS_VALIDATED = 'VALIDATED'
    STATUS_REJECTED = 'REJECTED'
    STATUS_ESTIMATED = 'ESTIMATED'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending validation'),
        (STATUS_VALIDATED, 'Validated'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_ESTIMATED, 'Estimated'),
    ]

    SOURCE_CUSTOMER = 'CUSTOMER'
    SOURCE_SMART = 'SMART'
    SOURCE_ESTIMATED = 'ESTIMATED'
    SOURCE_CHOICES = [
        (SOURCE_CUSTOMER, 'Customer submitted'),
        (SOURCE_SMART, 'Smart meter'),
        (SOURCE_ESTIMATED, 'System estimated'),
    ]

    meter = models.ForeignKey(Meter, on_delete=models.CASCADE, related_name='readings')
    # kWh value registered on the meter dial
    reading_value = models.DecimalField(max_digits=10, decimal_places=3)
    read_at = models.DateTimeField(validators=[validate_reading_not_in_future])
    submitted_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_CUSTOMER)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    rejection_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-read_at']
        # Prevent duplicate smart-meter readings for the same half-hour slot
        constraints = [
            models.UniqueConstraint(
                fields=['meter', 'read_at'],
                condition=models.Q(source='SMART'),
                name='unique_smart_reading_per_slot',
            )
        ]

    def __str__(self):
        return (
            f"Reading {self.reading_value} kWh @ {self.read_at:%Y-%m-%d %H:%M} "
            f"[{self.get_status_display()}]"
        )

    def consumption_since_previous(self):
        """Return kWh consumed since the previous validated reading, or None."""
        previous = (
            MeterReading.objects
            .filter(
                meter=self.meter,
                status=self.STATUS_VALIDATED,
                read_at__lt=self.read_at,
            )
            .order_by('-read_at')
            .first()
        )
        if previous is None:
            return None
        return self.reading_value - previous.reading_value
