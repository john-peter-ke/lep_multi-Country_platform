from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class UserProfile(models.Model):
    """Role and country binding for an auth.User.

    Deliberately a 1:1 profile rather than a custom AUTH_USER_MODEL: the
    starter may have applied migrations at clone time, and swapping the
    user model post-migrate is a multi-step migration not worth the
    budget here. See
    TECHNICAL_DECISIONS.md#roles--userprofile-over-custom-user.
    """

    class Role(models.TextChoices):
        LEP_ADMIN = "LEP_ADMIN", "LEP Administrator"
        COUNTRY_ADMIN = "COUNTRY_ADMIN", "Country Administrator"
        COUNTRY_OFFICER = "COUNTRY_OFFICER", "Country Officer"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    role = models.CharField(
        max_length=32, choices=Role.choices, default=Role.COUNTRY_OFFICER
    )
    country = models.ForeignKey(
        "countries.Country",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="user_profiles",
    )

    def clean(self):
        super().clean()
        if self.role != self.Role.LEP_ADMIN and not self.country_id:
            raise ValidationError(
                {"country": "Country is required for non-LEP roles."}
            )

    def __str__(self):
        return f"{self.user.username} ({self.role})"
