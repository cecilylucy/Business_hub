from django.core.validators import MinValueValidator
from django.db import models
from django.utils.crypto import get_random_string

STATUS_CHOICES = [
    ("pending", "Pending"),
    ("paid", "Paid"),
    ("processing", "Processing"),
    ("shipped", "Shipped"),
    ("delivered", "Delivered"),
    ("cancelled", "Cancelled"),
]
PAID_STATUSES = ("paid", "processing", "shipped", "delivered")
ORDER_BADGES = {
    "pending": "warning",
    "paid": "success",
    "processing": "info",
    "shipped": "primary",
    "delivered": "success",
    "cancelled": "secondary",
}
NUMBER_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_order_number():
    while True:
        number = "ORD-" + get_random_string(6, NUMBER_ALPHABET)
        if not Order.objects.filter(order_number=number).exists():
            return number


class Order(models.Model):
    business = models.ForeignKey(
        "business.BusinessProfile", on_delete=models.CASCADE, related_name="orders"
    )
    customer = models.ForeignKey(
        "journey.Customer", on_delete=models.SET_NULL, null=True, blank=True, related_name="orders"
    )
    inquiry = models.OneToOneField(
        "journey.Inquiry",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order",
    )
    order_number = models.CharField(max_length=20, unique=True, blank=True, editable=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    delivery_address = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.order_number

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = generate_order_number()
        super().save(*args, **kwargs)

    def recalculate_total(self):
        self.total = sum(item.line_total for item in self.items.all())
        self.save(update_fields=["total", "updated_at"])

    @property
    def badge(self):
        return ORDER_BADGES.get(self.status, "secondary")

    @property
    def is_paid(self):
        return self.status in PAID_STATUSES

    @property
    def can_pay(self):
        return self.status == "pending" and self.total > 0


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    product_name = models.CharField(max_length=160)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    def __str__(self):
        return f"{self.quantity} x {self.product_name}"

    def save(self, *args, **kwargs):
        if not self.product_name and self.product_id:
            self.product_name = self.product.name
        super().save(*args, **kwargs)

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class Payment(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
        ("cancelled", "Cancelled"),
    ]
    BADGES = {"pending": "warning", "success": "success", "failed": "danger", "cancelled": "secondary"}

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    phone = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    checkout_request_id = models.CharField(max_length=100, blank=True, db_index=True)
    merchant_request_id = models.CharField(max_length=100, blank=True)
    receipt_number = models.CharField(max_length=30, blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="pending")
    result_desc = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order.order_number} · {self.get_status_display()}"

    @property
    def badge(self):
        return self.BADGES.get(self.status, "secondary")
