"""
Factory-Boy factories for all domain models.
Used by tests — keeps test boilerplate minimal.
"""
import factory
from django.utils import timezone

from accounts.models import CustomerProfile, User
from meters.models import Meter, MeterReading
from tariffs.models import Agreement, Tariff


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.LazyAttribute(lambda o: f"{o.username}@example.com")
    first_name = "Test"
    last_name = factory.Sequence(lambda n: f"User{n}")
    is_staff = False


class CustomerProfileFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = CustomerProfile
        # The post_save signal on User auto-creates a CustomerProfile.
        # Use get_or_create so we don't try to insert a duplicate.
        django_get_or_create = ('user',)

    user = factory.SubFactory(UserFactory)
    account_number = factory.Sequence(lambda n: f"KRK-{n:06d}")
    address_line1 = "1 Test Street"
    city = "Wellington"
    postcode = "6011"


class MeterFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Meter

    customer = factory.SubFactory(CustomerProfileFactory)
    mpan_mprn = factory.Sequence(lambda n: f"{'1' * 13}"[:-len(str(n))] + str(n))
    serial_number = factory.Sequence(lambda n: f"SN{n:08d}")
    fuel_type = Meter.FUEL_ELECTRICITY
    is_smart = False
    installed_at = factory.LazyFunction(timezone.now)


class MeterReadingFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MeterReading

    meter = factory.SubFactory(MeterFactory)
    reading_value = factory.Sequence(lambda n: 1000 + n * 10)
    read_at = factory.LazyFunction(timezone.now)
    source = MeterReading.SOURCE_CUSTOMER
    status = MeterReading.STATUS_PENDING


class TariffFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Tariff

    name = factory.Sequence(lambda n: f"Standard Fixed {n}")
    tariff_type = Tariff.TARIFF_FIXED
    fuel_type = Tariff.FUEL_ELECTRICITY
    unit_rate = "28.50"
    standing_charge = "150.00"
    valid_from = factory.LazyFunction(lambda: timezone.now().date())
    is_active = True
