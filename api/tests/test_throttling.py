from unittest import mock

from django.core.cache import cache
from rest_framework.test import APITestCase
from rest_framework.throttling import ScopedRateThrottle

from api.tests.factories import make_country, make_user


class ThrottlingTests(APITestCase):
    """Proves the records_write scope is wired, not just configured.

The rate is lowered to 2/min for the duration of each test. DRF binds
SimpleRateThrottle.THROTTLE_RATES to the settings dict when the class
body is evaluated, so override_settings(REST_FRAMEWORK=...) does not
rebind it -- the class attribute is patched instead. The throttle cache
is cleared per test because its counters outlive a test's transaction
and are keyed by user id, which repeats across tests.
    """

    @classmethod
    def setUpTestData(cls):
        cls.wes = make_country("WES", "Westeros")
        cls.user = make_user("u", "COUNTRY_OFFICER", cls.wes)

    def setUp(self):
        cache.clear()
        patcher = mock.patch.object(
            ScopedRateThrottle,
            "THROTTLE_RATES",
            {**ScopedRateThrottle.THROTTLE_RATES, "records_write": "2/min"},
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def _payload(self, reference):
        return {
            "beneficiary_reference": reference,
            "program": "P",
            "status": "ACTIVE",
            "registration_date": "2024-01-01",
        }

    def test_records_write_throttle(self):
        self.client.force_authenticate(self.user)
        first = self.client.post("/api/v1/records/", self._payload("T-1"))
        second = self.client.post("/api/v1/records/", self._payload("T-2"))
        third = self.client.post("/api/v1/records/", self._payload("T-3"))

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(third.status_code, 429)
        self.assertEqual(third.data["code"], "throttled")
