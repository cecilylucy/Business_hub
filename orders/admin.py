from django.contrib import admin

from .models import Order, OrderItem, Payment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "business", "customer", "status", "total", "created_at")
    list_filter = ("status", "business")
    search_fields = ("order_number", "customer__name", "customer__phone")
    readonly_fields = ("order_number", "created_at", "updated_at")
    inlines = [OrderItemInline, PaymentInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("product_name", "order", "quantity", "unit_price")
    search_fields = ("product_name", "order__order_number")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "phone", "amount", "status", "receipt_number", "created_at")
    list_filter = ("status",)
    search_fields = ("order__order_number", "phone", "receipt_number", "checkout_request_id")
