from django.contrib import messages
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from business.utils import business_required, owned_or_404
from core.constants import CHANNEL_CHOICES
from core.shortcuts import confirm_delete, form_page
from core.utils import paginate

from .forms import AdCopyForm, CampaignForm, GenerateForm, TrackedLinkForm
from .generators import generate
from .models import AdCopy, Campaign, LinkClick, TrackedLink
from .utils import attach_full_urls, campaign_stats


def track_redirect(request, code):
    link = get_object_or_404(TrackedLink.objects.select_related("business", "product"), code=code)
    LinkClick.objects.create(
        link=link,
        referrer=request.META.get("HTTP_REFERER", "")[:500],
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:300],
    )
    TrackedLink.objects.filter(pk=link.pk).update(clicks=F("clicks") + 1)
    request.session["source_channel"] = link.channel
    request.session["source_link"] = link.pk
    return redirect(link.destination_url)


def _initial_from_query(request, *keys):
    return {key: request.GET[key] for key in keys if request.GET.get(key, "").isdigit()}


@business_required
def campaign_list(request):
    campaigns = Campaign.objects.filter(business=request.business).annotate(
        product_count=Count("products", distinct=True)
    )
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    now = timezone.now()
    if query:
        campaigns = campaigns.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if status == "scheduled":
        campaigns = campaigns.filter(start_at__gt=now)
    elif status == "active":
        campaigns = campaigns.filter(start_at__lte=now, end_at__gte=now)
    elif status == "ended":
        campaigns = campaigns.filter(end_at__lt=now)
    context = {
        "page_obj": paginate(request, campaigns.order_by("-start_at"), 10),
        "q": query,
        "status": status,
    }
    return render(request, "marketing/campaign_list.html", context)


@business_required
def campaign_create(request):
    form = CampaignForm(request.POST or None, business=request.business)
    if request.method == "POST" and form.is_valid():
        campaign = form.save(commit=False)
        campaign.business = request.business
        campaign.save()
        form.save_m2m()
        messages.success(request, "Campaign created.")
        return redirect("marketing:campaign_detail", pk=campaign.pk)
    return form_page(request, form, "New campaign", reverse("marketing:campaign_list"))


@business_required
def campaign_detail(request, pk):
    campaign = owned_or_404(Campaign, request, pk=pk)
    links = attach_full_urls(request, list(campaign.tracked_links.select_related("product")))
    context = {
        "campaign": campaign,
        "stats": campaign_stats(campaign),
        "products": campaign.products.select_related("category"),
        "links": links,
        "copies": campaign.ad_copies.select_related("product")[:5],
    }
    return render(request, "marketing/campaign_detail.html", context)


@business_required
def campaign_update(request, pk):
    campaign = owned_or_404(Campaign, request, pk=pk)
    form = CampaignForm(request.POST or None, instance=campaign, business=request.business)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Campaign updated.")
        return redirect("marketing:campaign_detail", pk=campaign.pk)
    return form_page(
        request,
        form,
        f"Edit {campaign.name}",
        reverse("marketing:campaign_detail", args=[campaign.pk]),
    )


@business_required
def campaign_delete(request, pk):
    campaign = owned_or_404(Campaign, request, pk=pk)
    if request.method == "POST":
        campaign.delete()
        messages.success(request, "Campaign deleted.")
        return redirect("marketing:campaign_list")
    return confirm_delete(
        request,
        campaign,
        reverse("marketing:campaign_detail", args=[campaign.pk]),
        "Tracked links and ad copies stay but are detached from this campaign.",
    )


@business_required
def adcopy_list(request):
    copies = AdCopy.objects.filter(business=request.business).select_related("product", "campaign")
    query = request.GET.get("q", "").strip()
    channel = request.GET.get("channel", "")
    if query:
        copies = copies.filter(Q(caption__icontains=query) | Q(hashtags__icontains=query))
    if channel:
        copies = copies.filter(channel=channel)
    context = {
        "page_obj": paginate(request, copies.order_by("-created_at"), 9),
        "q": query,
        "channel": channel,
        "channels": CHANNEL_CHOICES,
    }
    return render(request, "marketing/adcopy_list.html", context)


@business_required
def adcopy_generate(request):
    business = request.business
    initial = _initial_from_query(request, "product")
    copy_form = None
    if request.method == "POST" and "save" in request.POST:
        copy_form = AdCopyForm(request.POST, business=business, prefix="copy")
        gen_form = GenerateForm(business=business, initial=initial)
        if copy_form.is_valid():
            ad_copy = copy_form.save(commit=False)
            ad_copy.business = business
            ad_copy.save()
            messages.success(request, "Ad copy saved.")
            return redirect("marketing:adcopy_detail", pk=ad_copy.pk)
    elif request.method == "POST":
        gen_form = GenerateForm(request.POST, business=business)
        if gen_form.is_valid():
            cleaned = gen_form.cleaned_data
            data, source, note = generate(
                cleaned["product"], business, cleaned["channel"], cleaned["tone"], cleaned["use_ai"]
            )
            if source == "ai":
                messages.success(request, "Generated with Claude. Edit it below, then save.")
            else:
                messages.info(request, note or "Generated. Edit it below, then save.")
            copy_form = AdCopyForm(
                business=business,
                prefix="copy",
                initial={
                    "product": cleaned["product"],
                    "channel": cleaned["channel"],
                    "caption": data["caption"],
                    "hashtags": data["hashtags"],
                    "promo_text": data["promo_text"],
                },
            )
    else:
        gen_form = GenerateForm(business=business, initial=initial)
    return render(
        request,
        "marketing/adcopy_generate.html",
        {"gen_form": gen_form, "copy_form": copy_form},
    )


@business_required
def adcopy_create(request):
    form = AdCopyForm(
        request.POST or None,
        business=request.business,
        initial=_initial_from_query(request, "product", "campaign"),
    )
    if request.method == "POST" and form.is_valid():
        ad_copy = form.save(commit=False)
        ad_copy.business = request.business
        ad_copy.save()
        messages.success(request, "Ad copy saved.")
        return redirect("marketing:adcopy_detail", pk=ad_copy.pk)
    return form_page(request, form, "New ad copy", reverse("marketing:adcopy_list"))


@business_required
def adcopy_detail(request, pk):
    copy = owned_or_404(AdCopy.objects.select_related("product", "campaign"), request, pk=pk)
    return render(request, "marketing/adcopy_detail.html", {"copy": copy})


@business_required
def adcopy_update(request, pk):
    copy = owned_or_404(AdCopy, request, pk=pk)
    form = AdCopyForm(request.POST or None, instance=copy, business=request.business)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Ad copy updated.")
        return redirect("marketing:adcopy_detail", pk=copy.pk)
    return form_page(
        request, form, "Edit ad copy", reverse("marketing:adcopy_detail", args=[copy.pk])
    )


@business_required
def adcopy_delete(request, pk):
    copy = owned_or_404(AdCopy, request, pk=pk)
    if request.method == "POST":
        copy.delete()
        messages.success(request, "Ad copy deleted.")
        return redirect("marketing:adcopy_list")
    return confirm_delete(request, copy, reverse("marketing:adcopy_detail", args=[copy.pk]))


@business_required
def link_list(request):
    links = TrackedLink.objects.filter(business=request.business).select_related(
        "product", "campaign"
    )
    query = request.GET.get("q", "").strip()
    channel = request.GET.get("channel", "")
    if query:
        links = links.filter(Q(label__icontains=query) | Q(code__icontains=query))
    if channel:
        links = links.filter(channel=channel)
    page_obj = paginate(request, links.order_by("-created_at"), 10)
    attach_full_urls(request, page_obj.object_list)
    context = {"page_obj": page_obj, "q": query, "channel": channel, "channels": CHANNEL_CHOICES}
    return render(request, "marketing/trackedlink_list.html", context)


@business_required
def link_create(request):
    form = TrackedLinkForm(
        request.POST or None,
        business=request.business,
        initial=_initial_from_query(request, "product", "campaign"),
    )
    if request.method == "POST" and form.is_valid():
        link = form.save(commit=False)
        link.business = request.business
        link.save()
        messages.success(request, "Tracked link created.")
        return redirect("marketing:link_detail", pk=link.pk)
    return form_page(request, form, "New tracked link", reverse("marketing:link_list"))


@business_required
def link_detail(request, pk):
    link = owned_or_404(TrackedLink.objects.select_related("product", "campaign"), request, pk=pk)
    context = {
        "link": link,
        "full_url": request.build_absolute_uri(link.short_path),
        "recent_clicks": link.click_log.all()[:15],
        "inquiry_count": link.inquiries.count(),
    }
    return render(request, "marketing/trackedlink_detail.html", context)


@business_required
def link_update(request, pk):
    link = owned_or_404(TrackedLink, request, pk=pk)
    form = TrackedLinkForm(request.POST or None, instance=link, business=request.business)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tracked link updated.")
        return redirect("marketing:link_detail", pk=link.pk)
    return form_page(
        request, form, f"Edit {link.label}", reverse("marketing:link_detail", args=[link.pk])
    )


@business_required
def link_delete(request, pk):
    link = owned_or_404(TrackedLink, request, pk=pk)
    if request.method == "POST":
        link.delete()
        messages.success(request, "Tracked link deleted.")
        return redirect("marketing:link_list")
    return confirm_delete(
        request,
        link,
        reverse("marketing:link_detail", args=[link.pk]),
        "Anyone using this short link will get a 404 afterwards.",
    )
