from django.shortcuts import render

from business.utils import business_required

from .utils import build_dashboard


@business_required
def dashboard(request):
    try:
        days = int(request.GET.get("days", 30))
    except ValueError:
        days = 30
    if days not in (7, 30, 90):
        days = 30
    context = build_dashboard(request.business, days)
    context["days"] = days
    context["storefront_url"] = request.build_absolute_uri(request.business.get_absolute_url())
    return render(request, "analytics/dashboard.html", context)
