from django.db import models


class Country(models.Model):
    code = models.CharField(max_length=3, unique=True)
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "countries"

    def __str__(self):
        return f"{self.name} ({self.code})"


class CountryConfig(models.Model):
    """Country-specific behavior as data rather than forked code.

    `settings` holds flags such as requires_district and permitted
    programs; see ARCHITECTURE.md#country-specific-customization.
    """

    country = models.OneToOneField(
        Country, on_delete=models.CASCADE, related_name="config"
    )
    settings = models.JSONField(default=dict, blank=True)

    def get(self, key, default=None):
        return self.settings.get(key, default)

    def __str__(self):
        return f"Config for {self.country.code}"
