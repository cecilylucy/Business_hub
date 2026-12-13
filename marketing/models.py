from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string

from core.constants import CHANNEL_CHOICES

CODE_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def generate_code():
    while True:
        code = get_random_string(7, CODE_ALPHABET)
        if not TrackedLink.objects.filter(code=code).exists():
            return code


class Campaign(models.Model):
    STATUS_BADGES = {"scheduled": "info", "active": "success", "ended": "secondary"}

    business = models.ForeignKey(
        "business.BusinessProfile", on_delete=models.CASCADE, related_name="campaigns"
    )
    name = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default="instagram")
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    products = models.ManyToManyField("catalog.Product", blank=True, related_name="campaigns")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_at"]

    def __str__(self):
        return self.name

    @property
    def status(self):
        now = timezone.now()
        if now < self.start_at:
            return "scheduled"
        if now <= self.end_at:
            return "active"
        return "ended"

    @property
    def badge(self):
        return self.STATUS_BADGES[self.status]


class AdCopy(models.Model):
    business = models.ForeignKey(
        "business.BusinessProfile", on_delete=models.CASCADE, related_name="ad_copies"
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ad_copies",
    )
    campaign = models.ForeignKey(
        Campaign, on_delete=models.SET_NULL, null=True, blank=True, related_name="ad_copies"
    )
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default="instagram")
    caption = models.TextField()
    hashtags = models.CharField(max_length=500, blank=True)
    promo_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "ad copy"
        verbose_name_plural = "ad copies"

    def __str__(self):
        return f"{self.get_channel_display()} copy: {self.caption[:40]}"

    @property
    def full_text(self):
        parts = [self.caption, self.promo_text, self.hashtags]
        return "\n\n".join(part for part in parts if part)


class TrackedLink(models.Model):
    business = models.ForeignKey(
        "business.BusinessProfile", on_delete=models.CASCADE, related_name="tracked_links"
    )
    label = models.CharField(max_length=100)
    code = models.CharField(max_length=12, unique=True, default=generate_code, editable=False)
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default="instagram")
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tracked_links",
    )
    campaign = models.ForeignKey(
        Campaign, on_delete=models.SET_NULL, null=True, blank=True, related_name="tracked_links"
    )
    clicks = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.label} ({self.code})"

    @property
    def short_path(self):
        return reverse("go", args=[self.code])

    @property
    def destination_url(self):
        if self.product_id and self.product.is_active:
            return self.product.get_absolute_url()
        return self.business.get_absolute_url()


class LinkClick(models.Model):
    link = models.ForeignKey(TrackedLink, on_delete=models.CASCADE, related_name="click_log")
    clicked_at = models.DateTimeField(auto_now_add=True)
    referrer = models.CharField(max_length=500, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-clicked_at"]

    def __str__(self):
        return f"{self.link.code} @ {self.clicked_at:%Y-%m-%d %H:%M}"
