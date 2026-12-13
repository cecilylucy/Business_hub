from django.contrib import admin

from .models import BusinessProfile, OpeningHour


class OpeningHourInline(admin.TabularInline):
    model = OpeningHour
    extra = 0


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "city", "phone", "is_published", "storefront_views", "created_at")
    list_filter = ("is_published", "city")
    search_fields = ("name", "slug", "owner__username", "email", "phone", "city")
    readonly_fields = ("storefront_views", "created_at", "updated_at")
    inlines = [OpeningHourInline]


@admin.register(OpeningHour)
class OpeningHourAdmin(admin.ModelAdmin):
    list_display = ("business", "weekday", "opens", "closes", "is_closed")
    list_filter = ("weekday", "is_closed")
    search_fields = ("business__name",)
