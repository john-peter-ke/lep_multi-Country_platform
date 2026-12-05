"""Model-level isolation tests.

Exercises CountryScopedQuerySet.for_user() directly -- the single source
of truth for read scoping. These mirror the API tests but at a lower
level, so a regression pinpoints the broken layer instead of surfacing
as a puzzling HTTP assertion.
"""

from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from django.test import TestCase

from api.tests.factories import make_country, make_record, make_user
from records.models import OperationalRecord


class ForUserScopingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.wes = make_country("WES", "Westeros")
        cls.ess = make_country("ESS", "Essos")

        cls.lep = make_user("lep", "LEP_ADMIN")
        cls.wes_off = make_user("wo", "COUNTRY_OFFICER", cls.wes)
        cls.unaffiliated = make_user("nu", "COUNTRY_OFFICER", None)

        make_record(cls.wes, "W1")
        make_record(cls.ess, "E1")

    def test_lep_admin_sees_all(self):
        self.assertEqual(OperationalRecord.objects.for_user(self.lep).count(), 2)

    def test_country_user_sees_only_own_country(self):
        self.assertEqual(OperationalRecord.objects.for_user(self.wes_off).count(), 1)

    def test_unaffiliated_user_sees_none(self):
        self.assertEqual(
            OperationalRecord.objects.for_user(self.unaffiliated).count(), 0
        )

    def test_anonymous_user_sees_none(self):
        self.assertEqual(
            OperationalRecord.objects.for_user(AnonymousUser()).count(), 0
        )


class PerCountryUniquenessTests(TestCase):
    def test_same_reference_allowed_across_countries(self):
        wes = make_country("WES", "Westeros")
        ess = make_country("ESS", "Essos")
        make_record(wes, "0001")
        make_record(ess, "0001")  # must not raise

    def test_same_reference_rejected_within_country(self):
        wes = make_country("WES", "Westeros")
        make_record(wes, "0001")
        # atomic() keeps the test connection usable after the violation.
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                make_record(wes, "0001")
