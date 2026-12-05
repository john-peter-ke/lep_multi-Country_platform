from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import UserProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """Guarantee every user has a profile.

    A user without a profile would read as "no role, no country", which
    fails closed (sees nothing) rather than open -- but silently, which is
    hard to diagnose. get_or_create keeps this idempotent for users that
    already carry one.
    """
    if created:
        UserProfile.objects.get_or_create(user=instance)
