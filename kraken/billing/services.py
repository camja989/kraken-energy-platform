"""
Billing service: pure business logic for generating bills from meter readings.

Separated from tasks.py so it can be tested without Celery infrastructure.
"""
from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal

from django.db import models, transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

GST_RATE = Decimal('0.15')  # New Zealand GST


def generate_bill_for_meter(meter, period_start: date, period_end: date):
    """
    Generate (or regenerate) a Bill for a given meter and billing period.

    Algorithm:
    1. Find the Agreement in force during the period to get the tariff.
    2. Sum all validated readings in the period to calculate kWh consumed.
    3. For TRACKER tariffs, weight each half-hour slot's consumption by its
       wholesale rate; for FIXED/VARIABLE use the flat unit rate.
    4. Add standing charge (daily rate × days in period).
    5. Apply GST.
    6. Persist Bill + BillLineItem records atomically.
    """
    from billing.models import Bill, BillLineItem
    from meters.models import MeterReading
    from tariffs.models import Agreement

    agreement = (
        Agreement.objects
        .select_related('tariff')
        .filter(
            meter=meter,
            valid_from__lte=period_end,
        )
        .filter(models.Q(valid_to__gte=period_start) | models.Q(valid_to__isnull=True))
        .first()
    )

    if agreement is None:
        logger.warning(
            "No agreement found for meter %s in period %s–%s — skipping.",
            meter.pk, period_start, period_end,
        )
        return None

    tariff = agreement.tariff
    days_in_period = (period_end - period_start).days + 1

    # --- Energy charge ---
    readings = (
        MeterReading.objects
        .filter(
            meter=meter,
            status=MeterReading.STATUS_VALIDATED,
            read_at__date__range=(period_start, period_end),
        )
        .order_by('read_at')
    )

    if tariff.tariff_type == 'TRACKER':
        energy_amount, total_kwh = _calculate_tracker_energy(readings, tariff)
    else:
        total_kwh = _sum_consumption(readings)
        energy_amount = (total_kwh * tariff.unit_rate / 100).quantize(Decimal('0.01'))

    # --- Standing charge ---
    standing_amount = (
        tariff.standing_charge * days_in_period / 100
    ).quantize(Decimal('0.01'))

    subtotal = energy_amount + standing_amount
    gst = (subtotal * GST_RATE).quantize(Decimal('0.01'))
    total = subtotal + gst

    with transaction.atomic():
        bill, _ = Bill.objects.update_or_create(
            meter=meter,
            period_start=period_start,
            period_end=period_end,
            defaults={
                'customer': meter.customer,
                'status': Bill.STATUS_ISSUED,
                'issued_at': timezone.now(),
                'due_date': date(period_end.year, period_end.month + 1 if period_end.month < 12 else 1,
                                 20),  # Due 20th of following month (NZ convention)
                'total_amount': total,
            },
        )
        bill.line_items.all().delete()

        BillLineItem.objects.create(
            bill=bill,
            description=f"Energy consumption ({total_kwh:.3f} kWh @ {tariff.unit_rate} c/kWh)",
            item_type=BillLineItem.ITEM_ENERGY,
            quantity=total_kwh,
            unit_rate=tariff.unit_rate,
            amount=energy_amount,
        )
        BillLineItem.objects.create(
            bill=bill,
            description=f"Daily standing charge ({tariff.standing_charge} c/day × {days_in_period} days)",
            item_type=BillLineItem.ITEM_STANDING_CHARGE,
            quantity=Decimal(days_in_period),
            unit_rate=tariff.standing_charge,
            amount=standing_amount,
        )
        BillLineItem.objects.create(
            bill=bill,
            description="GST (15%)",
            item_type=BillLineItem.ITEM_VAT,
            quantity=Decimal('1'),
            unit_rate=gst,
            amount=gst,
        )

    logger.info("Generated bill #%d for meter %s: $%.2f", bill.pk, meter.pk, total)
    return bill


def _sum_consumption(readings) -> Decimal:
    """Return total kWh from an ordered queryset of validated readings."""
    values = list(readings.values_list('reading_value', flat=True))
    if len(values) < 2:
        return Decimal('0')
    return values[-1] - values[0]


def _calculate_tracker_energy(readings, tariff) -> tuple[Decimal, Decimal]:
    """
    For Tracker tariffs, calculate the cost by matching each reading interval
    to its corresponding half-hourly rate slot.
    Returns (total_cost_dollars, total_kwh).
    """
    from tariffs.models import TrackerRate

    total_cost = Decimal('0')
    total_kwh = Decimal('0')
    reading_list = list(readings)

    for i in range(1, len(reading_list)):
        prev = reading_list[i - 1]
        curr = reading_list[i]
        interval_kwh = curr.reading_value - prev.reading_value

        # Find the rate slot covering the midpoint of this interval
        midpoint = prev.read_at + (curr.read_at - prev.read_at) / 2
        rate_slot = (
            TrackerRate.objects
            .filter(tariff=tariff, valid_from__lte=midpoint, valid_to__gt=midpoint)
            .first()
        )
        rate = rate_slot.unit_rate if rate_slot else tariff.unit_rate
        total_cost += (interval_kwh * rate / 100).quantize(Decimal('0.01'))
        total_kwh += interval_kwh

    return total_cost, total_kwh

