from django.db.models.signals import post_save
from django.dispatch import receiver

from meters.models import MeterReading
from meters.tasks import process_meter_reading


@receiver(post_save, sender=MeterReading)
def trigger_reading_validation(sender, instance, created, **kwargs):
    """Dispatch async validation whenever a customer or smart-meter reading is created."""
    if created and instance.source in (MeterReading.SOURCE_CUSTOMER, MeterReading.SOURCE_SMART):
        process_meter_reading.delay(instance.pk)
