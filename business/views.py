from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import BusinessProfileForm, OpeningHourFormSet
from .utils import business_required, ensure_hours, get_user_business


@business_required
def profile_detail(request):
    business = request.business
    context = {
        "business": business,
        "hours": business.hours.all(),
        "storefront_url": request.build_absolute_uri(business.get_absolute_url()),
    }
    return render(request, "business/profile_detail.html", context)


@login_required
def profile_create(request):
    if get_user_business(request):
        return redirect("business:update")
    form = BusinessProfileForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        business = form.save(commit=False)
        business.owner = request.user
        business.save()
        ensure_hours(business)
        messages.success(request, "Business profile created. Now set your opening hours.")
        return redirect("business:update")
    return render(request, "business/profile_form.html", {"form": form, "formset": None})


@business_required
def profile_update(request):
    business = request.business
    ensure_hours(business)
    form = BusinessProfileForm(request.POST or None, request.FILES or None, instance=business)
    formset = OpeningHourFormSet(request.POST or None, instance=business)
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        form.save()
        formset.save()
        messages.success(request, "Business profile updated.")
        return redirect("business:profile")
    return render(
        request,
        "business/profile_form.html",
        {"form": form, "formset": formset, "business": business},
    )
