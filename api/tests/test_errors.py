from django.test import TestCase

from api.exceptions import api_exception_handler


class ErrorLeakTests(TestCase):
    def test_unhandled_returns_generic_500(self):
        response = api_exception_handler(RuntimeError("db password is hunter2"), {})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.data,
            {"detail": "Internal server error.", "code": "server_error"},
        )
        self.assertNotIn("hunter2", str(response.data))
