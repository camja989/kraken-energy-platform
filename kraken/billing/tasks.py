import logging
from datetime import date

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=120)
def generate_bill_for_meter_task(self, meter_id: int, period_start: str, period_end: str):
    """
    Async wrapper around billing.services.generate_bill_for_meter.

    Accepts ISO date strings (YYYY-MM-DD) for period_start/end so the task
    payload is JSON-serialisable.
    """
    from billing.services import generate_bill_for_meter
    from meters.models import Meter

    try:
        meter = Meter.objects.get(pk=meter_id)
        start = date.fromisoformat(period_start)
        end = date.fromisoformat(period_end)
        bill = generate_bill_for_meter(meter, start, end)
        return bill.pk if bill else None
    except Meter.DoesNotExist:
        logger.error("Meter %s not found — cannot generate bill.", meter_id)
        return None
    except Exception as exc:
        logger.warning("Bill generation failed for meter %s: %s", meter_id, exc)
        raise self.retry(exc=exc, countdown=2 ** self.request.retries * 120)


@shared_task
def generate_monthly_bills():
    """
    Scheduled task (runs on the 1st of each month via Celery Beat).
    Fans out individual generate_bill_for_meter_task calls for every active meter.
    """
    from meters.models import Meter
    from django.utils import timezone

    today = timezone.now().date()
    # Bill for the previous calendar month
    if today.month == 1:
        period_end = date(today.year - 1, 12, 31)
        period_start = date(today.year - 1, 12, 1)
    else:
        import calendar
        prev_month = today.month - 1
        last_day = calendar.monthrange(today.year, prev_month)[1]
        period_start = date(today.year, prev_month, 1)
        period_end = date(today.year, prev_month, last_day)

    active_meters = Meter.objects.filter(is_active=True).values_list('id', flat=True)
    dispatched = 0
    for meter_id in active_meters:
        generate_bill_for_meter_task.delay(
            meter_id,
            period_start.isoformat(),
            period_end.isoformat(),
        )
        dispatched += 1

    logger.info(
        "Dispatched %d bill generation tasks for period %s–%s.",
        dispatched, period_start, period_end,
    )
    return dispatched
