from django.db import models
from django.db.models import Q
from django.utils import timezone

from core.constants import CHANNEL_CHOICES

STATUS_CHOICES = [
    ("new", "New"),
    ("contacted", "Contacted"),
    ("negotiating", "Negotiating"),
    ("converted", "Converted"),
    ("lost", "Lost"),
]
CLOSED_STATUSES = ("converted", "lost")
STATUS_BADGES = {
    "new": "primary",
    "contacted": "info",
    "negotiating": "warning",
    "converted": "success",
    "lost": "secondary",
}


def overdue_filter():
    return Q(follow_up_date__lt=timezone.localdate()) & ~Q(status__in=CLOSED_STATUSES)


class Customer(models.Model):
    business = models.ForeignKey(
        "business.BusinessProfile", on_delete=models.CASCADE, related_name="customers"
    )
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["business", "phone"], name="unique_customer_phone")
        ]

    def __str__(self):
        return f"{self.name} ({self.phone})"


class Inquiry(models.Model):
    business = models.ForeignKey(
        "business.BusinessProfile", on_delete=models.CASCADE, related_name="inquiries"
    )
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="inquiries")
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inquiries",
    )
    tracked_link = models.ForeignKey(
        "marketing.TrackedLink",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inquiries",
    )
    source_channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default="direct")
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new")
    follow_up_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "inquiries"

    def __str__(self):
        return f"Inquiry #{self.pk} from {self.customer.name}"

    @property
    def is_overdue(self):
        return bool(
            self.follow_up_date
            and self.follow_up_date < timezone.localdate()
            and self.status not in CLOSED_STATUSES
        )

    @property
    def badge(self):
        return STATUS_BADGES.get(self.status, "secondary")


class FollowUp(models.Model):
    inquiry = models.ForeignKey(Inquiry, on_delete=models.CASCADE, related_name="followups")
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Note on inquiry #{self.inquiry_id}"
