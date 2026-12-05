from django.contrib.auth import get_user_model
from rest_framework import serializers

from .utils import country_of, role_of

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Read-only user representation with role and country flattened.

    Reads go through accounts.utils so the accessor seam stays intact.
    """

    role = serializers.SerializerMethodField()
    country = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "country"]
        read_only_fields = fields

    def get_role(self, obj):
        return role_of(obj)

    def get_country(self, obj):
        country = country_of(obj)
        if country is None:
            return None
        return {"id": country.id, "code": country.code}
