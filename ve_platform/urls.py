from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),
    # Session login for the browsable API in dev; prod.py drops the
    # browsable renderer.
    path("api-auth/", include("rest_framework.urls")),
    # Starter UI (dashboard + health) stays at the root.
    path("", include("core.urls")),
]
