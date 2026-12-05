"""Accessor seam.

Views, serializers, and querysets read role/country through these
functions instead of `user.profile.*` directly. If the project later
migrates to a custom AUTH_USER_MODEL (the recommended greenfield choice),
only this module changes.

Every helper is tolerant of a missing profile: tests, AnonymousUser, and
users created before the post_save signal existed all pass through here.
"""

LEP_ADMIN = "LEP_ADMIN"


def role_of(user):
    profile = getattr(user, "profile", None)
    return profile.role if profile else None


def country_of(user):
    profile = getattr(user, "profile", None)
    return profile.country if profile else None


def country_id_of(user):
    profile = getattr(user, "profile", None)
    return profile.country_id if profile else None


def is_lep_admin(user):
    return role_of(user) == LEP_ADMIN
