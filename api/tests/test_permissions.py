from rest_framework.test import APITestCase

from api.tests.factories import make_country, make_record, make_user
from records.models import OperationalRecord


class PermissionMatrixTests(APITestCase):
    """Mirrors the role matrix in API.md.

    Counts are asserted through a table so any weakening of
    CountryScopedQuerySet.for_user() fails at least one case rather than
    slipping through.
    """

    @classmethod
    def setUpTestData(cls):
        cls.wes = make_country("WES", "Westeros")
        cls.ess = make_country("ESS", "Essos")
        cls.ult = make_country("ULT", "Ulthos")

        cls.lep = make_user("lep", "LEP_ADMIN")
        cls.wes_admin = make_user("wa", "COUNTRY_ADMIN", cls.wes)
        cls.wes_off = make_user("wo", "COUNTRY_OFFICER", cls.wes)
        cls.ess_off = make_user("eo", "COUNTRY_OFFICER", cls.ess)

        for country in (cls.wes, cls.ess, cls.ult):
            for i in range(3):
                make_record(country, f"{country.code}-{i}")

    def _auth(self, user):
        self.client.force_authenticate(user)

    def test_records_scoping_by_role(self):
        cases = [
            (self.lep, 9),
            (self.wes_admin, 3),
            (self.wes_off, 3),
            (self.ess_off, 3),
        ]
        for user, expected in cases:
            with self.subTest(user=user.username):
                self._auth(user)
                response = self.client.get("/api/v1/records/")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data["count"], expected)

    def test_cross_country_detail_returns_404(self):
        wes_record = OperationalRecord.objects.filter(country=self.wes).first()
        self._auth(self.ess_off)
        response = self.client.get(f"/api/v1/records/{wes_record.id}/")
        self.assertEqual(response.status_code, 404)

    def test_country_dashboard_denied_cross_country(self):
        self._auth(self.ess_off)
        response = self.client.get(f"/api/v1/countries/{self.wes.id}/dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_central_dashboard_requires_lep_admin(self):
        self._auth(self.wes_admin)
        self.assertEqual(self.client.get("/api/v1/dashboard/").status_code, 403)
        self._auth(self.lep)
        self.assertEqual(self.client.get("/api/v1/dashboard/").status_code, 200)

    def test_cannot_post_record_into_other_country(self):
        self._auth(self.wes_off)
        response = self.client.post(
            "/api/v1/records/",
            {
                "beneficiary_reference": "X-1",
                "country": self.ess.id,
                "program": "P",
                "status": "ACTIVE",
                "registration_date": "2024-02-01",
            },
        )
        self.assertEqual(response.status_code, 201)
        record = OperationalRecord.objects.get(beneficiary_reference="X-1")
        self.assertEqual(
            record.country_id,
            self.wes.id,
            "write scoping failed -- record landed in Essos",
        )

    def test_unauthenticated_is_401(self):
        for url in ["/api/v1/records/", "/api/v1/countries/", "/api/v1/users/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 401)

    def test_validation_rejects_future_date(self):
        self._auth(self.wes_off)
        response = self.client.post(
            "/api/v1/records/",
            {
                "beneficiary_reference": "F-1",
                "program": "P",
                "status": "ACTIVE",
                "registration_date": "2999-01-01",
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_duplicate_reference_in_country_is_400(self):
        self._auth(self.wes_off)
        payload = {
            "beneficiary_reference": "DUP-1",
            "program": "P",
            "status": "ACTIVE",
            "registration_date": "2024-02-01",
        }
        self.assertEqual(self.client.post("/api/v1/records/", payload).status_code, 201)
        self.assertEqual(self.client.post("/api/v1/records/", payload).status_code, 400)
