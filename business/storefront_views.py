from django.contrib import messages
from django.db.models import F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from catalog.models import Category, Product
from core.constants import DEFAULT_CHANNEL
from core.utils import paginate
from journey.models import Customer, Inquiry
from marketing.models import TrackedLink

from .forms import PublicInquiryForm
from .models import BusinessProfile


def _get_business(request, slug):
    business = get_object_or_404(BusinessProfile, slug=slug)
    if not business.is_published and business.owner_id != request.user.id:
        raise Http404
    return business


def _is_owner(request, business):
    return request.user.is_authenticated and request.user.pk == business.owner_id


def _base_context(business):
    return {
        "business": business,
        "hours": business.hours.all(),
        "categories": Category.objects.filter(business=business).order_by("name"),
    }


def _create_inquiry(request, business, product, data):
    customer, _ = Customer.objects.get_or_create(
        business=business, phone=data["phone"], defaults={"name": data["name"]}
    )
    if customer.name != data["name"]:
        customer.name = data["name"]
        customer.save(update_fields=["name"])
    link = None
    link_id = request.session.get("source_link")
    if link_id:
        link = TrackedLink.objects.filter(pk=link_id, business=business).first()
    Inquiry.objects.create(
        business=business,
        customer=customer,
        product=product,
        source_channel=data["channel"],
        message=data["message"],
        tracked_link=link,
    )


def _process_inquiry(request, business, product):
    if request.method != "POST":
        initial = {"channel": request.session.get("source_channel", DEFAULT_CHANNEL)}
        return PublicInquiryForm(initial=initial), None
    form = PublicInquiryForm(request.POST)
    if not form.is_valid():
        return form, None
    if not form.cleaned_data["website"]:
        _create_inquiry(request, business, product, form.cleaned_data)
    messages.success(request, "Thank you! Your inquiry was sent and the owner will contact you.")
    return form, redirect("store:thanks", slug=business.slug)


def store_home(request, slug):
    business = _get_business(request, slug)
    form, response = _process_inquiry(request, business, None)
    if response:
        return response

    if request.method == "GET" and not _is_owner(request, business):
        BusinessProfile.objects.filter(pk=business.pk).update(
            storefront_views=F("storefront_views") + 1
        )

    products = Product.objects.filter(business=business, is_active=True).select_related("category")
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category_slug:
        products = products.filter(category__slug=category_slug)

    context = _base_context(business)
    context.update(
        {
            "page_obj": paginate(request, products.order_by("-created_at"), per_page=12),
            "q": query,
            "active_category": category_slug,
            "form": form,
        }
    )
    return render(request, "business/store/home.html", context)


def store_product(request, slug, product_slug):
    business = _get_business(request, slug)
    product = get_object_or_404(
        Product.objects.select_related("category"),
        business=business,
        slug=product_slug,
        is_active=True,
    )
    form, response = _process_inquiry(request, business, product)
    if response:
        return response

    if request.method == "GET" and not _is_owner(request, business):
        Product.objects.filter(pk=product.pk).update(views=F("views") + 1)

    related = Product.objects.filter(business=business, is_active=True).exclude(pk=product.pk)
    if product.category_id:
        related = related.filter(category_id=product.category_id)

    context = _base_context(business)
    context.update({"product": product, "related": related[:4], "form": form})
    return render(request, "business/store/product_detail.html", context)


def store_thanks(request, slug):
    business = _get_business(request, slug)
    return render(request, "business/store/inquiry_thanks.html", {"business": business})
