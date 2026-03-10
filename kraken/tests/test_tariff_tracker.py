import pytest
from django.utils import timezone

from tests.factories import TariffFactory


@pytest.mark.django_db
class TestTrackerRates:
    def test_rate_generation_creates_48_slots(self):
        from tariffs.tasks import _generate_half_hourly_rates
        slots = _generate_half_hourly_rates(timezone.now().date())
        assert len(slots) == 48

    def test_all_slots_are_30_minutes_apart(self):
        from tariffs.tasks import _generate_half_hourly_rates
        import datetime
        slots = _generate_half_hourly_rates(timezone.now().date())
        for start, end, _ in slots:
            assert (end - start) == datetime.timedelta(minutes=30)

    def test_rates_can_be_negative(self):
        """Tracker rates may go negative during excess renewable generation."""
        from tariffs.tasks import _generate_half_hourly_rates
        # Run many days; statistically we should hit a negative rate
        import random
        random.seed(42)
        all_rates = []
        for _ in range(30):
            slots = _generate_half_hourly_rates(timezone.now().date())
            all_rates.extend(rate for _, _, rate in slots)
        assert any(r < 0 for r in all_rates), "Expected some negative rates in 30 days of data"

    def test_refresh_task_creates_rates_for_tracker_tariff(self):
        from tariffs.models import TrackerRate
        from tariffs.tasks import refresh_tracker_rates

        tariff = TariffFactory(tariff_type='TRACKER')
        refresh_tracker_rates()

        assert TrackerRate.objects.filter(tariff=tariff).count() == 48

    def test_refresh_task_is_idempotent(self):
        """Running the task twice should not create duplicate slots."""
        from tariffs.models import TrackerRate
        from tariffs.tasks import refresh_tracker_rates

        tariff = TariffFactory(tariff_type='TRACKER')
        refresh_tracker_rates()
        refresh_tracker_rates()  # run again

        # Still 48 — get_or_create prevents duplicates
        assert TrackerRate.objects.filter(tariff=tariff).count() == 48
