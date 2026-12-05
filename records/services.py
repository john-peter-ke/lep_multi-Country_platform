"""Aggregation services.

Only these two functions read OperationalRecord outside a request-scoped
queryset, and both are deliberate:

- consolidated_stats() is the single intentional bypass of for_user().
  It aggregates across every country and must only be reached from
  views gated on IsLEPAdmin. Audited with:
      grep -rn "OperationalRecord.objects"
- country_stats() is not a bypass: it is narrowed to one country id.
  Callers confirm that id is the caller's own country (from their
  profile) or check it via IsSameCountryObject first.
"""

from django.db.models import Count, Q

from .models import OperationalRecord


def consolidated_stats():
    # Intentional bypass -- see module docstring.
    return (
        OperationalRecord.objects.values("country__code", "country__name")
        .annotate(
            total=Count("id"),
            active=Count("id", filter=Q(status="ACTIVE")),
            graduated=Count("id", filter=Q(status="GRADUATED")),
        )
        .order_by("country__code")
    )


def country_stats(country_id):
    qs = OperationalRecord.objects.filter(country_id=country_id)
    return {
        "total": qs.count(),
        "by_status": list(
            qs.values("status").annotate(n=Count("id")).order_by("status")
        ),
        "by_program": list(
            qs.values("program").annotate(n=Count("id")).order_by("-n", "program")
        ),
    }
