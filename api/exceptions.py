"""Uniform error responses.

Two rules:

1. An exception DRF does not handle becomes a generic 500 with no
   internals -- no stack trace, no model name, no query fragment.
2. DRF-handled single-detail exceptions are normalized to
   ``{detail, code}`` so clients can branch on a stable code instead of
   parsing prose. Field-level validation errors keep DRF's native
   ``{field: [messages]}`` shape because clients rely on per-field
   feedback.

See API.md#error-envelope.
"""

from rest_framework.response import Response
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        # Unhandled: log-worthy, but never echoed to the client.
        return Response(
            {"detail": "Internal server error.", "code": "server_error"},
            status=500,
        )

    if (
        isinstance(response.data, dict)
        and "detail" in response.data
        and len(response.data) == 1
    ):
        response.data = {
            "detail": str(response.data["detail"]),
            "code": getattr(exc, "default_code", "error"),
        }
    return response
