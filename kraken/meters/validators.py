from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_reading_not_in_future(value):
    if value > timezone.now():
        raise ValidationError("Meter reading date cannot be in the future.")


def validate_mpan(value: str):
    """
    Validate an electricity MPAN (Meter Point Administration Number).
    A standard MPAN is 21 digits. We accept the 13-digit core form too.
    """
    digits = value.replace(' ', '').replace('-', '')
    if not digits.isdigit() or len(digits) not in (13, 21):
        raise ValidationError(
            "MPAN must be 13 or 21 digits (spaces/hyphens allowed)."
        )


def validate_mprn(value: str):
    """
    Validate a gas MPRN (Meter Point Reference Number).
    An MPRN is 6–10 digits.
    """
    digits = value.replace(' ', '')
    if not digits.isdigit() or not (6 <= len(digits) <= 10):
        raise ValidationError("MPRN must be between 6 and 10 digits.")
