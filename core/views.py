from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

from accounts.utils import country_id_of, country_of, is_lep_admin
from records.models import OperationalRecord
from records.services import consolidated_stats, country_stats


@login_required
def dashboard(request):
    """Role-aware dashboard.

    LEP Administrators get the consolidated view across countries (the
    one named scoping bypass, reached only behind this role check);
    everyone else gets their own country's figures.
    """

    user = request.user
    if is_lep_admin(user):
        rows = list(consolidated_stats())
        return render(
            request,
            "core/central_dashboard.html",
            {"rows": rows, "total": sum(row["total"] for row in rows)},
        )

    country_id = country_id_of(user)
    stats = country_stats(country_id) if country_id else {}
    return render(
        request,
        "core/country_dashboard.html",
        {"country": country_of(user), **stats},
    )


@login_required
def records_list(request):
    qs = (
        OperationalRecord.objects.for_user(request.user)
        .select_related("country")[:100]
    )
    return render(request, "core/records.html", {"records": qs})


def health(request):
    # Unchanged from the starter -- HealthEndpointTests depends on this.
    return JsonResponse({"status": "ok"})
