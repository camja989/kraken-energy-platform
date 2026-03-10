import datetime
from datetime import date, timezone as dt_timezone
from decimal import Decimal

import pytest
from django.utils import timezone

from tests.factories import MeterFactory, MeterReadingFactory, TariffFactory, CustomerProfileFactory
from tariffs.models import Agreement


@pytest.mark.django_db
class TestBillingService:
    def _make_agreement(self, meter, tariff):
        return Agreement.objects.create(
            meter=meter,
            tariff=tariff,
            valid_from=date(2025, 1, 1),
        )

    def test_bill_generated_with_correct_total(self):
        from billing.services import generate_bill_for_meter

        profile = CustomerProfileFactory()
        meter = MeterFactory(customer=profile)
        tariff = TariffFactory(unit_rate='28.50000', standing_charge='150.00000')
        self._make_agreement(meter, tariff)

        period_start = date(2025, 6, 1)
        period_end = date(2025, 6, 30)

        # Create two readings 30 days apart to give 300 kWh consumption
        MeterReadingFactory(
            meter=meter, reading_value=1000,
            read_at=datetime.datetime(2025, 6, 1, 9, 0, tzinfo=dt_timezone.utc),
            status='VALIDATED',
        )
        MeterReadingFactory(
            meter=meter, reading_value=1300,
            read_at=datetime.datetime(2025, 6, 30, 9, 0, tzinfo=dt_timezone.utc),
            status='VALIDATED',
        )

        bill = generate_bill_for_meter(meter, period_start, period_end)

        assert bill is not None
        assert bill.meter == meter
        assert bill.period_start == period_start
        assert bill.period_end == period_end

        line_items = {li.item_type: li for li in bill.line_items.all()}
        assert 'ENERGY' in line_items
        assert 'STANDING_CHARGE' in line_items
        assert 'GST' in line_items

        # Energy: 300 kWh * 28.5 c/kWh / 100 = $85.50
        assert line_items['ENERGY'].amount == Decimal('85.50')

        # Standing: 30 days * 150 c/day / 100 = $45.00
        assert line_items['STANDING_CHARGE'].amount == Decimal('45.00')

        # GST: (85.5 + 45) * 0.15 = $19.58
        assert line_items['GST'].amount == Decimal('19.58')

        # Total = 85.50 + 45.00 + 19.58 = $150.08
        assert bill.total_amount == Decimal('150.08')

    def test_no_agreement_returns_none(self):
        from billing.services import generate_bill_for_meter
        meter = MeterFactory()
        bill = generate_bill_for_meter(meter, date(2025, 6, 1), date(2025, 6, 30))
        assert bill is None

    def test_bill_is_idempotent(self):
        """Regenerating a bill for the same period should update, not duplicate."""
        from billing.services import generate_bill_for_meter
        from billing.models import Bill

        profile = CustomerProfileFactory()
        meter = MeterFactory(customer=profile)
        tariff = TariffFactory()
        self._make_agreement(meter, tariff)

        period_start = date(2025, 6, 1)
        period_end = date(2025, 6, 30)

        MeterReadingFactory(
            meter=meter, reading_value=1000,
            read_at=datetime.datetime(2025, 6, 1, tzinfo=dt_timezone.utc),
            status='VALIDATED',
        )
        MeterReadingFactory(
            meter=meter, reading_value=1200,
            read_at=datetime.datetime(2025, 6, 30, tzinfo=dt_timezone.utc),
            status='VALIDATED',
        )

        bill1 = generate_bill_for_meter(meter, period_start, period_end)
        bill2 = generate_bill_for_meter(meter, period_start, period_end)

        # Same DB row, not a duplicate
        assert bill1.pk == bill2.pk
        assert Bill.objects.filter(meter=meter, period_start=period_start).count() == 1
