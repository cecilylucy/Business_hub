from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from business.utils import business_required, owned_or_404
from core.shortcuts import confirm_delete, form_page
from core.utils import paginate
from orders.models import Order
from orders.utils import convert_inquiry_to_order

from .forms import FollowUpForm, InquiryForm
from .models import STATUS_CHOICES, Inquiry, overdue_filter


@business_required
def inquiry_list(request):
    business = request.business
    inquiries = Inquiry.objects.filter(business=business).select_related("customer", "product")
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    overdue = request.GET.get("overdue") == "1"
    if query:
        inquiries = inquiries.filter(
            Q(customer__name__icontains=query)
            | Q(customer__phone__icontains=query)
            | Q(message__icontains=query)
            | Q(product__name__icontains=query)
        )
    if status in dict(STATUS_CHOICES):
        inquiries = inquiries.filter(status=status)
    if overdue:
        inquiries = inquiries.filter(overdue_filter())
    counts = dict(
        Inquiry.objects.filter(business=business).values_list("status").annotate(n=Count("id"))
    )
    chips = [{"key": key, "label": label, "count": counts.get(key, 0)} for key, label in STATUS_CHOICES]
    context = {
        "page_obj": paginate(request, inquiries.order_by("-created_at"), 12),
        "q": query,
        "status": status,
        "overdue": overdue,
        "chips": chips,
        "total": sum(counts.values()),
    }
    return render(request, "journey/inquiry_list.html", context)


@business_required
def inquiry_create(request):
    form = InquiryForm(request.POST or None, business=request.business)
    if request.method == "POST" and form.is_valid():
        inquiry = form.save()
        messages.success(request, "Inquiry recorded.")
        return redirect("journey:inquiry_detail", pk=inquiry.pk)
    return form_page(request, form, "New inquiry", reverse("journey:inquiry_list"))


@business_required
def inquiry_detail(request, pk):
    inquiry = owned_or_404(
        Inquiry.objects.select_related("customer", "product", "tracked_link"), request, pk=pk
    )
    note_form = FollowUpForm(request.POST or None)
    if request.method == "POST" and note_form.is_valid():
        note = note_form.save(commit=False)
        note.inquiry = inquiry
        note.save()
        messages.success(request, "Note added.")
        return redirect("journey:inquiry_detail", pk=inquiry.pk)
    context = {
        "inquiry": inquiry,
        "followups": inquiry.followups.all(),
        "note_form": note_form,
        "order": Order.objects.filter(inquiry=inquiry).first(),
        "status_choices": STATUS_CHOICES,
    }
    return render(request, "journey/inquiry_detail.html", context)


@business_required
def inquiry_update(request, pk):
    inquiry = owned_or_404(Inquiry.objects.select_related("customer"), request, pk=pk)
    form = InquiryForm(request.POST or None, instance=inquiry, business=request.business)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Inquiry updated.")
        return redirect("journey:inquiry_detail", pk=inquiry.pk)
    return form_page(
        request, form, "Edit inquiry", reverse("journey:inquiry_detail", args=[inquiry.pk])
    )


@business_required
def inquiry_delete(request, pk):
    inquiry = owned_or_404(Inquiry, request, pk=pk)
    if request.method == "POST":
        inquiry.delete()
        messages.success(request, "Inquiry deleted.")
        return redirect("journey:inquiry_list")
    return confirm_delete(
        request,
        inquiry,
        reverse("journey:inquiry_detail", args=[inquiry.pk]),
        "Orders created from this inquiry are kept.",
    )


@business_required
@require_POST
def inquiry_status(request, pk):
    inquiry = owned_or_404(Inquiry, request, pk=pk)
    status = request.POST.get("status", "")
    if status not in dict(STATUS_CHOICES):
        messages.error(request, "Choose a valid status.")
    else:
        inquiry.status = status
        follow_up = request.POST.get("follow_up_date", "")
        if follow_up:
            inquiry.follow_up_date = follow_up
        inquiry.save()
        messages.success(request, f"Status changed to {inquiry.get_status_display()}.")
    return redirect("journey:inquiry_detail", pk=inquiry.pk)


@business_required
@require_POST
def inquiry_convert(request, pk):
    inquiry = owned_or_404(
        Inquiry.objects.select_related("customer", "product"), request, pk=pk
    )
    existing = Order.objects.filter(inquiry=inquiry).first()
    if existing:
        messages.info(request, "This inquiry already has an order.")
        return redirect("orders:order_detail", pk=existing.pk)
    if inquiry.product is None:
        messages.error(request, "Link a product to this inquiry before converting it.")
        return redirect("journey:inquiry_update", pk=inquiry.pk)
    order = convert_inquiry_to_order(inquiry)
    messages.success(request, f"Order {order.order_number} created from the inquiry.")
    return redirect("orders:order_detail", pk=order.pk)
