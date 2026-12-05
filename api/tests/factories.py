"""Test helpers.

Centralizes user/profile creation so the permission-matrix tests stay
readable and stay correct if UserProfile is ever migrated to a custom
user model: only this module knows how a role/country binding is built.
"""

from django.contrib.auth import get_user_model

from accounts.models import UserProfile
from countries.models import Country
from records.models import OperationalRecord

User = get_user_model()


def make_user(username, role, country=None):
    user = User.objects.create_user(username=username, password="x")
    UserProfile.objects.update_or_create(
        user=user, defaults={"role": role, "country": country}
    )
    # Re-read the user: creating the profile inside the post_save signal
    # caches the reverse relation on this instance, and update_or_create()
    # then writes through a separate instance -- so the in-memory copy
    # would keep reporting the default role.
    return User.objects.get(pk=user.pk)


def make_country(code, name):
    return Country.objects.create(code=code, name=name)


def make_record(country, ref, status="ACTIVE", program="P", district=""):
    return OperationalRecord.objects.create(
        country=country,
        beneficiary_reference=ref,
        program=program,
        status=status,
        district=district,
        registration_date="2024-01-01",
    )
