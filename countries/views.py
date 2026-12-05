from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.utils import country_id_of, is_lep_admin
from api.permissions import IsSameCountryObject

from .models import Country
from .serializers import CountrySerializer


class CountryViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Countries the caller may see.

    The queryset is filtered before object lookup, so a cross-country
detail request returns 404 (the row is invisible) instead of 403 --
the caller cannot enumerate which country ids exist.
    """

    serializer_class = CountrySerializer
    permission_classes = [IsAuthenticated, IsSameCountryObject]

    def get_queryset(self):
        qs = Country.objects.filter(is_active=True)
        if is_lep_admin(self.request.user):
            return qs
        return qs.filter(id=country_id_of(self.request.user))
