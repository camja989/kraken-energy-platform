import pytest
from django.utils import timezone

from tests.factories import MeterFactory, MeterReadingFactory


@pytest.mark.django_db
class TestMeterReadingValidation:
    """
    Tests for the meter reading validation Celery task.
    The task is called synchronously (CELERY_TASK_ALWAYS_EAGER not needed —
    we call the private _validate_reading function directly to unit-test the logic).
    """

    def _validate(self, reading):
        from meters.tasks import _validate_reading
        _validate_reading(reading)
        reading.refresh_from_db()

    def test_first_reading_is_always_validated(self):
        reading = MeterReadingFactory(reading_value=1000)
        self._validate(reading)
        assert reading.status == 'VALIDATED'

    def test_reading_higher_than_previous_is_validated(self):
        meter = MeterFactory()
        MeterReadingFactory(
            meter=meter, reading_value=1000,
            read_at=timezone.now() - timezone.timedelta(days=30),
            status='VALIDATED',
        )
        reading = MeterReadingFactory(meter=meter, reading_value=1200)
        self._validate(reading)
        assert reading.status == 'VALIDATED'

    def test_backwards_reading_is_rejected(self):
        meter = MeterFactory()
        MeterReadingFactory(
            meter=meter, reading_value=5000,
            read_at=timezone.now() - timezone.timedelta(days=30),
            status='VALIDATED',
        )
        reading = MeterReadingFactory(meter=meter, reading_value=4000)
        self._validate(reading)
        assert reading.status == 'REJECTED'
        assert '4000' in reading.rejection_reason
        assert '5000' in reading.rejection_reason

    def test_duplicate_processing_is_idempotent(self):
        """Re-running validation on an already-validated reading should not change it."""
        reading = MeterReadingFactory(reading_value=1000, status='VALIDATED')
        from meters.tasks import process_meter_reading
        # task should return early without error
        process_meter_reading(reading.pk)
        reading.refresh_from_db()
        assert reading.status == 'VALIDATED'

    def test_missing_reading_does_not_raise(self):
        """process_meter_reading with a non-existent PK should silently succeed."""
        from meters.tasks import process_meter_reading
        # Should not raise; just log and return
        process_meter_reading(99999)
