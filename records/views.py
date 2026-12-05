from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from accounts.utils import country_of, is_lep_admin

from .models import OperationalRecord
from .serializers import OperationalRecordSerializer


class OperationalRecordViewSet(viewsets.ModelViewSet):
    """Country-scoped operational records.

    Read scoping: get_queryset() -> for_user(). Write scoping:
    perform_create() forces the caller's own country unless the caller
    is an LEP Administrator.
    """

    serializer_class = OperationalRecordSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["status", "program", "district"]
    ordering_fields = ["registration_date", "created_at"]

    def get_queryset(self):
        return OperationalRecord.objects.for_user(self.request.user)

    def get_throttles(self):
        # Writes are stricter than reads (API.md#rate-limits).
        if self.request.method == "POST":
            self.throttle_scope = "records_write"
        return super().get_throttles()

    def perform_create(self, serializer):
        user = self.request.user
        if is_lep_admin(user):
            country = serializer.validated_data.get("country")
        else:
            country = country_of(user)
        if country is None:
            raise ValidationError(
                {"country": "LEP administrators must specify a country."}
            )
        serializer.save(country=country, created_by=user)
