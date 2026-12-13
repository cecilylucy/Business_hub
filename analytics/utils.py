from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, F, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from catalog.models import Product
from core.constants import CHANNEL_CHOICES
from journey.models import STATUS_CHOICES, Inquiry, overdue_filter
from marketing.models import Campaign, TrackedLink
from orders.models import PAID_STATUSES, Order, OrderItem


def build_dashboard(business, days=30):
    today = timezone.localdate()
    first_day = today - timedelta(days=days - 1)

    links = TrackedLink.objects.filter(business=business)
    inquiries = Inquiry.objects.filter(business=business)
    orders = Order.objects.filter(business=business).exclude(status="cancelled")
    paid_orders = orders.filter(status__in=PAID_STATUSES)

    product_views = Product.objects.filter(business=business).aggregate(n=Sum("views"))["n"] or 0
    total_views = business.storefront_views + product_views
    total_clicks = links.aggregate(n=Sum("clicks"))["n"] or 0
    inquiry_count = inquiries.count()
    converted = inquiries.filter(status="converted").count()
    order_count = orders.count()
    paid_count = paid_orders.count()
    revenue = paid_orders.aggregate(t=Sum("total"))["t"] or Decimal("0")

    funnel_values = [
        ("Views", total_views),
        ("Link clicks", total_clicks),
        ("Inquiries", inquiry_count),
        ("Orders", order_count),
        ("Paid", paid_count),
    ]
    peak = max((value for _, value in funnel_values), default=0) or 1
    funnel = [
        {"label": label, "value": value, "pct": max(round(value / peak * 100), 4)}
        for label, value in funnel_values
    ]

    clicks_by_channel = dict(links.values_list("channel").annotate(n=Sum("clicks")))
    inquiries_by_channel = dict(inquiries.values_list("source_channel").annotate(n=Count("id")))
    converted_by_channel = dict(
        inquiries.filter(status="converted").values_list("source_channel").annotate(n=Count("id"))
    )
    channel_rows = [
        {
            "key": key,
            "label": label,
            "clicks": clicks_by_channel.get(key) or 0,
            "inquiries": inquiries_by_channel.get(key) or 0,
            "converted": converted_by_channel.get(key) or 0,
        }
        for key, label in CHANNEL_CHOICES
    ]
    best_channel = max(channel_rows, key=lambda r: (r["converted"], r["inquiries"], r["clicks"]))
    if not (best_channel["converted"] or best_channel["inquiries"] or best_channel["clicks"]):
        best_channel = None

    per_day = {
        row["day"]: row["n"]
        for row in orders.filter(created_at__date__gte=first_day)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(n=Count("id"))
    }
    day_list = [first_day + timedelta(days=i) for i in range(days)]

    status_counts = dict(inquiries.values_list("status").annotate(n=Count("id")))

    top_products = (
        OrderItem.objects.filter(order__business=business)
        .exclude(order__status="cancelled")
        .values("product_name")
        .annotate(
            units=Sum("quantity"),
            revenue=Sum(
                F("quantity") * F("unit_price"),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            ),
        )
        .order_by("-units")[:5]
    )

    chart_data = {
        "channels": {
            "labels": [row["label"] for row in channel_rows],
            "clicks": [row["clicks"] for row in channel_rows],
            "inquiries": [row["inquiries"] for row in channel_rows],
        },
        "orders": {
            "labels": [day.strftime("%d %b") for day in day_list],
            "values": [per_day.get(day, 0) for day in day_list],
        },
        "statuses": {
            "labels": [label for _, label in STATUS_CHOICES],
            "values": [status_counts.get(key, 0) for key, _ in STATUS_CHOICES],
        },
    }

    now = timezone.now()
    return {
        "total_views": total_views,
        "total_clicks": total_clicks,
        "inquiry_count": inquiry_count,
        "order_count": order_count,
        "paid_count": paid_count,
        "revenue": revenue,
        "conversion_rate": round(converted / inquiry_count * 100, 1) if inquiry_count else 0,
        "funnel": funnel,
        "channel_rows": channel_rows,
        "best_channel": best_channel,
        "top_products": top_products,
        "top_viewed": Product.objects.filter(business=business, views__gt=0).order_by("-views")[:5],
        "recent_inquiries": inquiries.select_related("customer", "product")[:6],
        "overdue_count": inquiries.filter(overdue_filter()).count(),
        "active_campaigns": Campaign.objects.filter(
            business=business, start_at__lte=now, end_at__gte=now
        ).count(),
        "chart_data": chart_data,
    }
