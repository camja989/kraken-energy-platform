import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from tests.factories import CustomerProfileFactory, MeterFactory, MeterReadingFactory, UserFactory


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(db):
    user = UserFactory()
    CustomerProfileFactory(user=user)
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


@pytest.mark.django_db
class TestMeterReadingAPI:
    def test_list_requires_authentication(self, api_client):
        url = reverse('meterreading-list')
        response = api_client.get(url)
        assert response.status_code == 401

    def test_customer_can_only_see_own_readings(self, db):
        user1 = UserFactory()
        profile1 = CustomerProfileFactory(user=user1)
        user2 = UserFactory()
        profile2 = CustomerProfileFactory(user=user2)

        meter1 = MeterFactory(customer=profile1)
        meter2 = MeterFactory(customer=profile2)

        MeterReadingFactory(meter=meter1, status='VALIDATED')
        MeterReadingFactory(meter=meter2, status='VALIDATED')

        client = APIClient()
        client.force_authenticate(user=user1)
        response = client.get(reverse('meterreading-list'))

        assert response.status_code == 200
        # user1 should only see meter1's reading
        mpans = {r['meter'] for r in response.data['results']}
        assert meter1.pk in mpans
        assert meter2.pk not in mpans

    def test_submit_reading_triggers_validation(self, auth_client, mocker):
        client, user = auth_client
        meter = MeterFactory(customer=user.profile)
        mock_task = mocker.patch('meters.tasks.process_meter_reading.delay')

        response = client.post(reverse('meterreading-list'), {
            'meter': meter.pk,
            'reading_value': '1500.000',
            'read_at': '2025-06-15T10:00:00Z',
            'source': 'CUSTOMER',
        })
        assert response.status_code == 201
        mock_task.assert_called_once()

    def test_cannot_submit_reading_for_other_customers_meter(self, auth_client):
        client, user = auth_client
        other_profile = CustomerProfileFactory()
        other_meter = MeterFactory(customer=other_profile)

        response = client.post(reverse('meterreading-list'), {
            'meter': other_meter.pk,
            'reading_value': '1500.000',
            'read_at': '2025-06-15T10:00:00Z',
        })
        assert response.status_code == 400


@pytest.mark.django_db
class TestBillAPI:
    def test_list_bills_only_returns_own_bills(self, db):
        from billing.models import Bill
        from datetime import date

        user1 = UserFactory()
        profile1 = CustomerProfileFactory(user=user1)
        user2 = UserFactory()
        profile2 = CustomerProfileFactory(user=user2)

        meter1 = MeterFactory(customer=profile1)
        meter2 = MeterFactory(customer=profile2)

        Bill.objects.create(
            customer=profile1, meter=meter1,
            period_start=date(2025, 5, 1), period_end=date(2025, 5, 31),
            total_amount='120.00', status='ISSUED',
        )
        Bill.objects.create(
            customer=profile2, meter=meter2,
            period_start=date(2025, 5, 1), period_end=date(2025, 5, 31),
            total_amount='99.00', status='ISSUED',
        )

        client = APIClient()
        client.force_authenticate(user=user1)

        response = client.get(reverse('bill-list'))
        assert response.status_code == 200
        assert response.data['count'] == 1
        assert response.data['results'][0]['total_amount'] == '120.00'
