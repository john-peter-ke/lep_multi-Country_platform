from django.conf import settings
from django.db import models

from accounts.utils import country_id_of, is_lep_admin


class CountryScopedQuerySet(models.QuerySet):
    """Single source of truth for country scoping.

    Every read path goes through for_user(): LEP Administrators see
    across countries, all other roles see exactly their own country, and
    anything unaffiliated (no profile, no country, anonymous) sees
    nothing. The only intentional bypass is
    records.services.consolidated_stats, which is gated on IsLEPAdmin.

    See ARCHITECTURE.md#isolation-guarantees.
    """

    def for_user(self, user):
        if user.is_authenticated and is_lep_admin(user):
            return self
        country_id = country_id_of(user)
        if country_id:
            return self.filter(country_id=country_id)
        return self.none()


class OperationalRecord(models.Model):
    class Status(models.TextChoices):
        REGISTERED = "REGISTERED", "Registered"
        ACTIVE = "ACTIVE", "Active"
        GRADUATED = "GRADUATED", "Graduated"
        EXITED = "EXITED", "Exited"

    beneficiary_reference = models.CharField(max_length=50)
    country = models.ForeignKey(
        "countries.Country", on_delete=models.PROTECT, related_name="records"
    )
    district = models.CharField(max_length=100, blank=True)
    program = models.CharField(max_length=100)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.REGISTERED
    )
    registration_date = models.DateField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="records",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = CountryScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-registration_date", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["country", "beneficiary_reference"],
                name="uniq_beneficiary_per_country",
            ),
        ]
        indexes = [
            models.Index(fields=["country", "status"], name="idx_country_status"),
            models.Index(
                fields=["country", "registration_date"],
                name="idx_country_regdate",
            ),
        ]

    def __str__(self):
        return f"{self.beneficiary_reference} ({self.country.code})"
