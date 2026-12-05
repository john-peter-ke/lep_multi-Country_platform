"""Error responses.

Stub: keeps ``api.exceptions.api_exception_handler`` importable so the
EXCEPTION_HANDLER path in settings resolves from the first migration on.
The real implementation (sanitized 500s, {detail, code} normalization)
lands with its own commit.
"""

from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    return exception_handler(exc, context)
