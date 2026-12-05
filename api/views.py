from django.contrib.auth import get_user_model
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.serializers import UserSerializer
from accounts.utils import country_id_of, is_lep_admin
from api.permissions import IsLEPAdmin, IsSameCountryObject
from countries.models import Country
from records.services import consolidated_stats, country_stats

User = get_user_model()


class CentralDashboardView(APIView):
    """HQ rollup across every country.

    Calls records.services.consolidated_stats -- the one intentional
    scoping bypass -- and is gated on IsLEPAdmin, so the bypass is
    reachable only by the role that is allowed to see all countries.
    """

    permission_classes = [IsLEPAdmin]
    throttle_scope = "dashboard"

    def get(self, request):
        rows = list(consolidated_stats())
        return Response(
            {
                "countries": rows,
                "totals": {
                    "beneficiaries": sum(row["total"] for row in rows),
                    "active": sum(row["active"] for row in rows),
                },
            }
        )


class CountryDashboardView(APIView):
    """Per-country rollup.

    404 when the country does not exist, 403 when it exists but belongs
    to another country -- the object-level permission decides, so a
    country user cannot read a neighbour's figures.
    """

    permission_classes = [IsAuthenticated, IsSameCountryObject]
    throttle_scope = "dashboard"

    def get(self, request, pk):
        country = Country.objects.filter(pk=pk).first()
        if country is None:
            return Response(
                {"detail": "Not found.", "code": "not_found"}, status=404
            )
        self.check_object_permissions(request, country)
        return Response({"country": country.code, **country_stats(country.id)})


class UserListView(generics.ListAPIView):
    """Users visible to the caller.

    select_related keeps the serializer's profile/country reads from
    turning into per-row queries. A caller with no country binding sees
    nobody -- returning the full queryset there would leak the HQ team.
    """

    serializer_class = UserSerializer

    def get_queryset(self):
        qs = User.objects.select_related("profile__country").order_by("username")
        if is_lep_admin(self.request.user):
            return qs
        country_id = country_id_of(self.request.user)
        if not country_id:
            return qs.none()
        return qs.filter(profile__country_id=country_id)
