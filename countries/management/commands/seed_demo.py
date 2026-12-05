from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from accounts.models import UserProfile
from countries.models import Country, CountryConfig
from records.models import OperationalRecord

User = get_user_model()

COUNTRY_DATA = [
    ("WES", "Westeros", 120),
    ("ESS", "Essos", 85),
    ("ULT", "Ulthos", 95),
]

USERS = [
    ("lep_admin", "LEP_ADMIN", None),
    ("wes_admin", "COUNTRY_ADMIN", "WES"),
    ("wes_officer", "COUNTRY_OFFICER", "WES"),
    ("ess_officer", "COUNTRY_OFFICER", "ESS"),
]


class Command(BaseCommand):
    help = (
        "Provision countries, configs, demo users, and sample records. "
        "Idempotent -- safe to re-run."
    )

    def handle(self, *args, **options):
        for code, name, total in COUNTRY_DATA:
            country, _ = Country.objects.get_or_create(
                code=code, defaults={"name": name}
            )
            CountryConfig.objects.get_or_create(
                country=country,
                defaults={
                    "settings": {
                        # Westeros demonstrates the config seam: the
                        # serializer requires a district there.
                        "requires_district": code == "WES",
                        "programs": [
                            "Food Security",
                            "Education",
                            "Livelihoods",
                        ],
                    }
                },
            )
            for i in range(total):
                OperationalRecord.objects.get_or_create(
                    country=country,
                    beneficiary_reference=f"{code}-{i:04d}",
                    defaults={
                        "district": "Central",
                        "program": "Food Security",
                        "status": "ACTIVE",
                        "registration_date": "2024-01-15",
                    },
                )

        for username, role, code in USERS:
            country = Country.objects.filter(code=code).first() if code else None
            user, created = User.objects.get_or_create(
                username=username, defaults={"is_staff": True}
            )
            if created:
                user.set_password("demo-pass-123")
                user.save()
            # The profile is auto-created by accounts.signals; this makes
            # re-runs converge on the intended role/country instead of
            # leaving whatever a previous run wrote.
            UserProfile.objects.update_or_create(
                user=user, defaults={"role": role, "country": country}
            )

        self.stdout.write(
            self.style.SUCCESS("Seeded. Login: lep_admin / demo-pass-123")
        )
