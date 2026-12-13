from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

from core.utils import unique_slugify


class Category(models.Model):
    business = models.ForeignKey(
        "business.BusinessProfile", on_delete=models.CASCADE, related_name="categories"
    )
    name = models.CharField(max_length=80)
    slug = models.SlugField(max_length=60, blank=True)
    description = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [
            models.UniqueConstraint(
                fields=["business", "slug"], name="unique_category_slug_per_business"
            )
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(
                self,
                self.name,
                Category.objects.filter(business_id=self.business_id),
                max_length=60,
            )
        super().save(*args, **kwargs)


class Product(models.Model):
    business = models.ForeignKey(
        "business.BusinessProfile", on_delete=models.CASCADE, related_name="products"
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="products"
    )
    name = models.CharField(max_length=140)
    slug = models.SlugField(max_length=90, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    is_active = models.BooleanField(default=True)
    views = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "slug"], name="unique_product_slug_per_business"
            )
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(
                self,
                self.name,
                Product.objects.filter(business_id=self.business_id),
                max_length=90,
            )
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("store:product", args=[self.business.slug, self.slug])

    @property
    def in_stock(self):
        return self.stock > 0
