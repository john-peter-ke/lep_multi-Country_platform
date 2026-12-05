from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from countries.views import CountryViewSet
from records.views import OperationalRecordViewSet

from . import views

# CRUD resources go through the router; the aggregates below do not fit a
# router's conventions and are declared explicitly. See
# TECHNICAL_DECISIONS.md#api-view-structure.
router = DefaultRouter()
router.register("records", OperationalRecordViewSet, basename="record")
router.register("countries", CountryViewSet, basename="country")

urlpatterns = [
    path("v1/auth/token/", obtain_auth_token),
    path("v1/dashboard/", views.CentralDashboardView.as_view()),
    path("v1/countries/<int:pk>/dashboard/", views.CountryDashboardView.as_view()),
    path("v1/users/", views.UserListView.as_view()),
    path("v1/", include(router.urls)),
]
