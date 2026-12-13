from django.contrib import admin

from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "business", "slug", "created_at")
    list_filter = ("business",)
    search_fields = ("name", "slug", "business__name")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "business", "category", "price", "stock", "is_active", "views")
    list_filter = ("is_active", "category", "business")
    search_fields = ("name", "slug", "description", "business__name")
    readonly_fields = ("views", "created_at", "updated_at")
