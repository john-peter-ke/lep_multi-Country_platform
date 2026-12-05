from rest_framework.permissions import BasePermission

from accounts.utils import country_id_of, is_lep_admin, role_of


class IsLEPAdmin(BasePermission):
    """HQ-level access: the only role that sees across countries."""

    message = "LEP Administrator role required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and is_lep_admin(request.user)
        )


class IsCountryAdminOrAbove(BasePermission):
    """Country administration, or HQ."""

    message = "Country Administrator or LEP Administrator required."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and role_of(request.user) in {"LEP_ADMIN", "COUNTRY_ADMIN"}
        )


class IsSameCountryObject(BasePermission):
    """Object-level country check.

    LEP Administrators pass. Everyone else must share the object's
    country. For a Country instance the "country" of the object is its
    own id; for any country-bound model it is country_id.
    """

    message = "Not permitted for this country."

    def has_object_permission(self, request, view, obj):
        if is_lep_admin(request.user):
            return True
        obj_country_id = getattr(obj, "country_id", None) or getattr(obj, "id", None)
        user_country_id = country_id_of(request.user)
        return obj_country_id is not None and obj_country_id == user_country_id
