from datetime import time
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import get_object_or_404, redirect

from .models import OpeningHour


def get_user_business(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return None
    try:
        return user.business
    except ObjectDoesNotExist:
        return None


def business_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        business = get_user_business(request)
        if business is None:
            messages.info(request, "Set up your business profile first.")
            return redirect("business:create")
        request.business = business
        return view(request, *args, **kwargs)

    return login_required(wrapper)


def owned_or_404(model, request, **lookup):
    return get_object_or_404(model, business=request.business, **lookup)


def ensure_hours(business):
    existing = set(business.hours.values_list("weekday", flat=True))
    OpeningHour.objects.bulk_create(
        [
            OpeningHour(
                business=business,
                weekday=day,
                opens=time(8, 0),
                closes=time(18, 0),
                is_closed=(day == 6),
            )
            for day in range(7)
            if day not in existing
        ]
    )
