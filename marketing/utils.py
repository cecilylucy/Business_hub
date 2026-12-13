from django.db.models import Sum

from journey.models import Inquiry
from orders.models import PAID_STATUSES, Order

from .models import LinkClick


def attach_full_urls(request, links):
    for link in links:
        link.full_url = request.build_absolute_uri(link.short_path)
    return links


def campaign_stats(campaign):
    inquiries = Inquiry.objects.filter(tracked_link__campaign=campaign)
    orders = Order.objects.filter(inquiry__tracked_link__campaign=campaign).exclude(
        status="cancelled"
    )
    revenue = orders.filter(status__in=PAID_STATUSES).aggregate(total=Sum("total"))["total"] or 0
    return {
        "clicks": LinkClick.objects.filter(link__campaign=campaign).count(),
        "inquiries": inquiries.count(),
        "orders": orders.count(),
        "revenue": revenue,
    }
