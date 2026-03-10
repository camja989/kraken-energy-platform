import uuid

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import CustomerProfile, User


@receiver(post_save, sender=User)
def create_customer_profile(sender, instance, created, **kwargs):
    """Automatically create a CustomerProfile when a new User is registered."""
    if created and not instance.is_staff and not instance.is_superuser:
        CustomerProfile.objects.create(
            user=instance,
            account_number=_generate_account_number(),
        )


def _generate_account_number() -> str:
    """Generate a unique 10-character account number prefixed with 'KRK-'."""
    suffix = uuid.uuid4().hex[:6].upper()
    return f"KRK-{suffix}"
