from django.core.exceptions import ImproperlyConfigured
from .base import *  # noqa: F401,F403

if SECRET_KEY == "development-only-key-change-before-deployment":
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY must be set to a secure value in production"
    )

DEBUG = False
SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}