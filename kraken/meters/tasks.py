import logging
import statistics

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_meter_reading(self, reading_id: int):
    """
    Asynchronously validate a newly submitted meter reading.

    Validation rules:
    1. Reading must not be lower than the previous validated reading.
    2. Daily consumption must not be more than 3 standard deviations above
       the customer's average (anomaly detection for billing fraud / stuck meters).

    On failure the task retries up to 3 times with exponential back-off.
    """
    # Import here to avoid circular imports in the module scope
    from meters.models import MeterReading

    try:
        reading = MeterReading.objects.select_related('meter').get(pk=reading_id)
    except MeterReading.DoesNotExist:
        logger.error("MeterReading %s not found — skipping.", reading_id)
        return

    if reading.status != MeterReading.STATUS_PENDING:
        logger.info("MeterReading %s already processed — skipping.", reading_id)
        return

    try:
        _validate_reading(reading)
    except Exception as exc:
        logger.warning("Transient error validating reading %s: %s", reading_id, exc)
        raise self.retry(exc=exc, countdown=2 ** self.request.retries * 60)


def _validate_reading(reading):
    """Run validation logic and persist the result."""
    from meters.models import MeterReading

    previous = (
        MeterReading.objects
        .filter(
            meter=reading.meter,
            status=MeterReading.STATUS_VALIDATED,
            read_at__lt=reading.read_at,
        )
        .order_by('-read_at')
        .first()
    )

    # Rule 1: reading cannot go backwards (unless meter was replaced)
    if previous and reading.reading_value < previous.reading_value:
        reading.status = MeterReading.STATUS_REJECTED
        reading.rejection_reason = (
            f"Reading {reading.reading_value} is less than previous reading "
            f"{previous.reading_value} on {previous.read_at:%Y-%m-%d}."
        )
        reading.save(update_fields=['status', 'rejection_reason'])
        logger.info("Reading %s rejected: backwards reading.", reading.pk)
        return

    # Rule 2: anomaly detection — flag unusually high daily consumption
    if previous:
        days_elapsed = max((reading.read_at.date() - previous.read_at.date()).days, 1)
        daily_kwh = float(reading.reading_value - previous.reading_value) / days_elapsed

        recent_readings = list(
            MeterReading.objects
            .filter(meter=reading.meter, status=MeterReading.STATUS_VALIDATED)
            .order_by('-read_at')[:12]
            .values_list('reading_value', flat=True)
        )

        if len(recent_readings) >= 3:
            deltas = [
                float(recent_readings[i] - recent_readings[i + 1])
                for i in range(len(recent_readings) - 1)
            ]
            mean_daily = statistics.mean(deltas)
            stdev = statistics.stdev(deltas) if len(deltas) > 1 else 0

            if stdev > 0 and daily_kwh > mean_daily + 3 * stdev:
                reading.status = MeterReading.STATUS_REJECTED
                reading.rejection_reason = (
                    f"Daily consumption of {daily_kwh:.1f} kWh/day is more than "
                    f"3 standard deviations above your average ({mean_daily:.1f} kWh/day). "
                    "Please re-submit or contact support."
                )
                reading.save(update_fields=['status', 'rejection_reason'])
                logger.info("Reading %s rejected: anomaly detected.", reading.pk)
                return

    reading.status = MeterReading.STATUS_VALIDATED
    reading.save(update_fields=['status'])
    logger.info("Reading %s validated successfully.", reading.pk)


@shared_task
def estimate_missing_readings():
    """
    Nightly task: create estimated readings for meters that have not submitted
    a reading in the last 30 days. Uses a simple linear extrapolation from
    the two most recent validated readings.
    """
    from meters.models import Meter, MeterReading

    cutoff = timezone.now() - timezone.timedelta(days=30)
    stale_meters = (
        Meter.objects
        .filter(is_active=True)
        .exclude(readings__read_at__gte=cutoff)
    )

    created = 0
    for meter in stale_meters:
        last_two = list(
            MeterReading.objects
            .filter(meter=meter, status=MeterReading.STATUS_VALIDATED)
            .order_by('-read_at')[:2]
        )
        if len(last_two) < 2:
            continue

        newer, older = last_two
        days = max((newer.read_at.date() - older.read_at.date()).days, 1)
        daily_rate = (newer.reading_value - older.reading_value) / days
        days_since = (timezone.now().date() - newer.read_at.date()).days

        estimated_value = newer.reading_value + daily_rate * days_since
        MeterReading.objects.create(
            meter=meter,
            reading_value=estimated_value,
            read_at=timezone.now(),
            source=MeterReading.SOURCE_ESTIMATED,
            status=MeterReading.STATUS_ESTIMATED,
        )
        created += 1

    logger.info("Estimated %d missing readings.", created)
    return created
