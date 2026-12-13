from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import F
from django.db.models.functions import Greatest

from catalog.models import Product

from .models import Order, OrderItem, Payment


def convert_inquiry_to_order(inquiry):
    with transaction.atomic():
        order = Order.objects.create(
            business=inquiry.business,
            customer=inquiry.customer,
            inquiry=inquiry,
            status="pending",
        )
        product = inquiry.product
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name=product.name,
            unit_price=product.price,
            quantity=1,
        )
        order.recalculate_total()
        inquiry.status = "converted"
        inquiry.save(update_fields=["status", "updated_at"])
    return order


def mark_order_paid(order):
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status != "pending":
            return False
        order.status = "paid"
        order.save(update_fields=["status", "updated_at"])
        for item in order.items.all():
            if item.product_id:
                Product.objects.filter(pk=item.product_id).update(
                    stock=Greatest(F("stock") - item.quantity, 0)
                )
    return True


def apply_callback(payload):
    # Daraja nests the result under Body.stkCallback; CallbackMetadata.Item is a list of {Name, Value}
    callback = (payload.get("Body") or {}).get("stkCallback") or {}
    checkout_id = callback.get("CheckoutRequestID")
    if not checkout_id:
        return
    payment = Payment.objects.select_related("order").filter(checkout_request_id=checkout_id).first()
    if payment is None or payment.status == "success":
        return
    code = callback.get("ResultCode")
    payment.result_desc = str(callback.get("ResultDesc") or "")[:255]
    if code == 0:
        items = {
            item.get("Name"): item.get("Value")
            for item in (callback.get("CallbackMetadata") or {}).get("Item", [])
        }
        payment.status = "success"
        payment.receipt_number = str(items.get("MpesaReceiptNumber", ""))[:30]
        try:
            if items.get("Amount") is not None:
                payment.amount = Decimal(str(items["Amount"]))
        except InvalidOperation:
            pass
        payment.save()
        mark_order_paid(payment.order)
    else:
        payment.status = "cancelled" if code == 1032 else "failed"
        payment.save()
