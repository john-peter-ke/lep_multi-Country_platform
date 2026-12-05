from django.utils import timezone
from rest_framework import serializers

from accounts.utils import country_of, is_lep_admin

from .models import OperationalRecord


class OperationalRecordSerializer(serializers.ModelSerializer):
    """Operational record serializer.

    Write-side isolation lives here and in perform_create:

    * `country` is read-only for every role except LEP Administrator.
      A Country Officer or Country Admin therefore cannot choose the
      country of a record at all -- a POST carrying ``country: <other>``
      has the field ignored, and perform_create() writes the caller's
      own country.
    * LEP Administrators span countries, so `country` is writable for
      them and required: without it a record would have no owner.

    Validation is config-driven: `requires_district` is read from the
    target country's CountryConfig, so a country with different rules is
    a data row rather than a code branch.
    """

    country_code = serializers.CharField(source="country.code", read_only=True)

    class Meta:
        model = OperationalRecord
        fields = [
            "id",
            "beneficiary_reference",
            "country",
            "country_code",
            "district",
            "program",
            "status",
            "registration_date",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {"country": {"required": False}}

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user is None or not is_lep_admin(user):
            fields["country"].read_only = True
            fields["country"].required = False
        return fields

    def validate_registration_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError(
                "Registration date cannot be in the future."
            )
        return value

    def validate(self, attrs):
        user = self.context["request"].user
        country = attrs.get("country") or country_of(user)
        # A country without a CountryConfig row falls back to "no
        # country-specific rules" rather than raising DoesNotExist.
        config = getattr(country, "config", None)
        if (
            config is not None
            and config.get("requires_district")
            and not attrs.get("district")
        ):
            raise serializers.ValidationError(
                {"district": "Required in this country."}
            )

        # Composite uniqueness is enforced by the database. DRF will not
        # build its automatic UniqueTogetherValidator here because
        # `country` is read-only for scoped roles, so without this check a
        # duplicate submission would surface as an unhandled IntegrityError
        # (500) instead of a field error. The constraint remains the real
        # guard -- this only turns the common case into a 400.
        reference = attrs.get("beneficiary_reference")
        if country is not None and reference:
            duplicates = OperationalRecord.objects.filter(
                country=country, beneficiary_reference=reference
            )
            if self.instance is not None:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise serializers.ValidationError(
                    {
                        "beneficiary_reference": (
                            "A record with this reference already exists "
                            "in this country."
                        )
                    }
                )
        return attrs
