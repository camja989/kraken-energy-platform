from django.db import models

from meters.models import Meter


class Tariff(models.Model):
    TARIFF_FIXED = 'FIXED'
    TARIFF_VARIABLE = 'VARIABLE'
    TARIFF_TRACKER = 'TRACKER'
    TARIFF_TYPE_CHOICES = [
        (TARIFF_FIXED, 'Fixed — locked rate for term'),
        (TARIFF_VARIABLE, 'Variable — rate set by supplier'),
        (TARIFF_TRACKER, 'Tracker — follows wholesale market price (Agile-style)'),
    ]

    FUEL_ELECTRICITY = 'ELEC'
    FUEL_GAS = 'GAS'
    FUEL_CHOICES = [
        (FUEL_ELECTRICITY, 'Electricity'),
        (FUEL_GAS, 'Gas'),
    ]

    name = models.CharField(max_length=100)
    tariff_type = models.CharField(max_length=20, choices=TARIFF_TYPE_CHOICES)
    fuel_type = models.CharField(max_length=4, choices=FUEL_CHOICES)
    # Base unit rate in cents/kWh (or p/kWh). For TRACKER tariffs this is the
    # wholesale baseline; actual rates per half-hour are stored in TrackerRate.
    unit_rate = models.DecimalField(
        max_digits=8, decimal_places=5,
        help_text="cents (or pence) per kWh",
    )
    standing_charge = models.DecimalField(
        max_digits=8, decimal_places=5,
        help_text="cents (or pence) per day",
    )
    valid_from = models.DateField()
    valid_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['fuel_type', 'name']

    def __str__(self):
        return f"{self.name} ({self.get_tariff_type_display()}, {self.get_fuel_type_display()})"


class TrackerRate(models.Model):
    """
    Half-hourly unit rates for Tracker/Agile tariffs.

    Rates are typically published 1 day ahead by the system operator.
    They can go negative during periods of excess renewable generation —
    customers are *paid* to consume electricity.
    """
    tariff = models.ForeignKey(Tariff, on_delete=models.CASCADE, related_name='tracker_rates')
    valid_from = models.DateTimeField(db_index=True)
    valid_to = models.DateTimeField(db_index=True)
    # Rate in cents/kWh — can be negative!
    unit_rate = models.DecimalField(max_digits=10, decimal_places=5)

    class Meta:
        ordering = ['valid_from']
        constraints = [
            models.UniqueConstraint(
                fields=['tariff', 'valid_from'],
                name='unique_tracker_rate_per_slot',
            )
        ]

    def __str__(self):
        return f"{self.tariff.name}: {self.unit_rate}c/kWh @ {self.valid_from:%Y-%m-%d %H:%M}"


class Agreement(models.Model):
    """
    Links a customer meter to a tariff for a given date range.
    A meter should only have one active agreement per fuel type at a time.
    """
    meter = models.ForeignKey(Meter, on_delete=models.CASCADE, related_name='agreements')
    tariff = models.ForeignKey(Tariff, on_delete=models.CASCADE, related_name='agreements')
    valid_from = models.DateField()
    valid_to = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-valid_from']

    def __str__(self):
        to = self.valid_to.strftime('%Y-%m-%d') if self.valid_to else 'present'
        return f"{self.meter} on {self.tariff.name} ({self.valid_from} → {to})"

    @property
    def is_active(self):
        from django.utils import timezone
        today = timezone.now().date()
        return self.valid_from <= today and (self.valid_to is None or self.valid_to >= today)
