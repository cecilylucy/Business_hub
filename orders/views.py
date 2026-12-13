import json

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from business.utils import business_required, owned_or_404
from core.shortcuts import confirm_delete
from core.utils import normalize_msisdn, paginate

from . import daraja
from .forms import OrderForm, OrderItemFormSet
from .models import STATUS_CHOICES, Order, Payment
from .utils import apply_callback, mark_order_paid


def _is_ajax(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _pay_response(request, order, ok, message, **extra):
    if _is_ajax(request):
        return JsonResponse({"ok": ok, "message": message, **extra}, status=200 if ok else 400)
    (messages.success if ok else messages.error)(request, message)
    return redirect("orders:order_detail", pk=order.pk)


@business_required
def order_list(request):
    orders = Order.objects.filter(business=request.business).select_related("customer")
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if query:
        orders = orders.filter(
            Q(order_number__icontains=query)
            | Q(customer__name__icontains=query)
            | Q(customer__phone__icontains=query)
        )
    if status in dict(STATUS_CHOICES):
        orders = orders.filter(status=status)
    context = {
        "page_obj": paginate(request, orders.order_by("-created_at"), 12),
        "q": query,
        "status": status,
        "status_choices": STATUS_CHOICES,
    }
    return render(request, "orders/order_list.html", context)


def _save_order(request, order, title):
    business = request.business
    form = OrderForm(request.POST or None, instance=order, business=business)
    formset = OrderItemFormSet(
        request.POST or None, instance=order, form_kwargs={"business": business}
    )
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            saved = form.save()
            formset.instance = saved
            formset.save()
            saved.recalculate_total()
        messages.success(request, "Order saved.")
        return None, redirect("orders:order_detail", pk=saved.pk)
    context = {"form": form, "formset": formset, "title": title, "order": order}
    return render(request, "orders/order_form.html", context), None


@business_required
def order_create(request):
    page, response = _save_order(request, Order(business=request.business), "New order")
    return response or page


@business_required
def order_update(request, pk):
    order = owned_or_404(Order, request, pk=pk)
    page, response = _save_order(request, order, f"Edit {order.order_number}")
    return response or page


@business_required
def order_detail(request, pk):
    order = owned_or_404(Order.objects.select_related("customer", "inquiry"), request, pk=pk)
    context = {
        "order": order,
        "items": order.items.select_related("product"),
        "payments": order.payments.all(),
        "status_choices": STATUS_CHOICES,
        "mpesa_ready": settings.MPESA_CONFIGURED,
    }
    return render(request, "orders/order_detail.html", context)


@business_required
def order_delete(request, pk):
    order = owned_or_404(Order, request, pk=pk)
    if request.method == "POST":
        order.delete()
        messages.success(request, "Order deleted.")
        return redirect("orders:order_list")
    return confirm_delete(
        request,
        order,
        reverse("orders:order_detail", args=[order.pk]),
        "Its items and payment records are deleted too.",
    )


@business_required
@require_POST
def order_status(request, pk):
    order = owned_or_404(Order, request, pk=pk)
    status = request.POST.get("status", "")
    if status not in dict(STATUS_CHOICES):
        messages.error(request, "Choose a valid status.")
    else:
        order.status = status
        order.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Order marked {order.get_status_display().lower()}.")
    return redirect("orders:order_detail", pk=order.pk)


@business_required
@require_POST
def order_mark_paid(request, pk):
    order = owned_or_404(Order.objects.select_related("customer"), request, pk=pk)
    if not order.can_pay:
        messages.error(request, "Only pending orders with a total can be marked as paid.")
        return redirect("orders:order_detail", pk=order.pk)
    Payment.objects.create(
        order=order,
        phone=order.customer.phone if order.customer else "",
        amount=order.total,
        status="success",
        receipt_number="MANUAL",
        result_desc="Marked as paid manually",
    )
    mark_order_paid(order)
    messages.success(request, "Order marked as paid.")
    return redirect("orders:order_detail", pk=order.pk)


@business_required
@require_POST
def order_pay(request, pk):
    order = owned_or_404(Order, request, pk=pk)
    try:
        phone = normalize_msisdn(request.POST.get("phone", ""))
    except ValueError as exc:
        return _pay_response(request, order, False, str(exc))
    if not order.can_pay:
        return _pay_response(request, order, False, "This order cannot be paid right now.")
    if not settings.MPESA_CONFIGURED:
        return _pay_response(
            request,
            order,
            False,
            "M-Pesa is not configured yet. Add your Daraja keys to .env, "
            "or use 'Mark as paid' while developing.",
        )
    try:
        result = daraja.stk_push(order, phone)
    except daraja.DarajaError as exc:
        return _pay_response(request, order, False, str(exc))
    payment = Payment.objects.create(
        order=order,
        phone=phone,
        amount=order.total,
        checkout_request_id=result.get("CheckoutRequestID", ""),
        merchant_request_id=result.get("MerchantRequestID", ""),
    )
    return _pay_response(
        request,
        order,
        True,
        result.get("CustomerMessage") or "Check your phone and enter your M-Pesa PIN.",
        payment_id=payment.pk,
        status_url=reverse("orders:payment_status", args=[payment.pk]),
    )


@business_required
def payment_status(request, payment_id):
    payment = get_object_or_404(
        Payment.objects.select_related("order"), pk=payment_id, order__business=request.business
    )
    return JsonResponse(
        {
            "status": payment.status,
            "receipt": payment.receipt_number,
            "message": payment.result_desc,
            "order_status": payment.order.status,
        }
    )


@csrf_exempt
@require_POST
def mpesa_callback(request):
    acknowledgement = JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})
    try:
        payload = json.loads(request.body)
    except ValueError:
        return acknowledgement
    apply_callback(payload)
    return acknowledgement
