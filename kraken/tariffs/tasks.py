import logging
import random
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def refresh_tracker_rates():
    """
    Simulate fetching next-day half-hourly wholesale electricity prices and
    storing them as TrackerRate objects.

    In production this would call an OPAL/Elexon API (or similar) to retrieve
    real N2EX / day-ahead auction prices.  Here we generate plausible synthetic
    prices with time-of-day peaks and occasional negative rates (excess wind).
    """
    from tariffs.models import Tariff, TrackerRate

    tracker_tariffs = Tariff.objects.filter(
        tariff_type=Tariff.TARIFF_TRACKER, is_active=True
    )
    if not tracker_tariffs.exists():
        logger.info("No active tracker tariffs found — skipping rate refresh.")
        return

    tomorrow = timezone.now().date() + timedelta(days=1)
    created_total = 0

    for tariff in tracker_tariffs:
        slots = _generate_half_hourly_rates(tomorrow)
        created = 0
        for slot_start, slot_end, rate in slots:
            _, was_created = TrackerRate.objects.get_or_create(
                tariff=tariff,
                valid_from=slot_start,
                defaults={'valid_to': slot_end, 'unit_rate': rate},
            )
            if was_created:
                created += 1
        logger.info("Created %d tracker rate slots for tariff '%s'.", created, tariff.name)
        created_total += created

    return created_total


def _generate_half_hourly_rates(date):
    """
    Generate 48 half-hourly rate tuples (valid_from, valid_to, rate_cents_per_kwh)
    for a given date with realistic time-of-day shaping:
    - Night valley (00:00–06:00): low rates, ~5–15 c/kWh
    - Morning peak (07:00–09:00): high rates, ~20–40 c/kWh
    - Midday solar dip (11:00–14:00): sometimes negative due to excess solar
    - Evening peak (17:00–20:00): highest rates, ~25–50 c/kWh
    """
    from django.utils.timezone import make_aware
    import datetime

    slots = []
    for half_hour in range(48):
        hour = half_hour // 2
        slot_start = make_aware(
            datetime.datetime.combine(date, datetime.time(hour, (half_hour % 2) * 30))
        )
        slot_end = slot_start + timedelta(minutes=30)

        if 0 <= hour < 6:             # Night valley
            rate = round(random.uniform(3.0, 15.0), 5)
        elif 7 <= hour < 9:           # Morning peak
            rate = round(random.uniform(20.0, 40.0), 5)
        elif 11 <= hour < 14:         # Midday solar — occasionally negative
            rate = round(random.uniform(-5.0, 25.0), 5)
        elif 17 <= hour < 20:         # Evening peak
            rate = round(random.uniform(25.0, 55.0), 5)
        else:                         # Shoulder periods
            rate = round(random.uniform(10.0, 25.0), 5)

        slots.append((slot_start, slot_end, rate))

    return slots
