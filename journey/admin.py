from django.contrib import admin

from .models import Customer, FollowUp, Inquiry


class FollowUpInline(admin.TabularInline):
    model = FollowUp
    extra = 0


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email", "business", "created_at")
    list_filter = ("business",)
    search_fields = ("name", "phone", "email")


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "product", "source_channel", "status", "follow_up_date", "business")
    list_filter = ("status", "source_channel", "business")
    search_fields = ("customer__name", "customer__phone", "message", "product__name")
    inlines = [FollowUpInline]


@admin.register(FollowUp)
class FollowUpAdmin(admin.ModelAdmin):
    list_display = ("inquiry", "note", "created_at")
    search_fields = ("note", "inquiry__customer__name")
