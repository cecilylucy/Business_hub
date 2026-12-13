from django.contrib import admin

from .models import AdCopy, Campaign, LinkClick, TrackedLink


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ("name", "business", "channel", "start_at", "end_at", "status")
    list_filter = ("channel", "business")
    search_fields = ("name", "description", "business__name")
    filter_horizontal = ("products",)


@admin.register(AdCopy)
class AdCopyAdmin(admin.ModelAdmin):
    list_display = ("caption_preview", "business", "product", "channel", "created_at")
    list_filter = ("channel", "business")
    search_fields = ("caption", "hashtags", "promo_text", "product__name")

    @admin.display(description="Caption")
    def caption_preview(self, obj):
        return obj.caption[:60]


@admin.register(TrackedLink)
class TrackedLinkAdmin(admin.ModelAdmin):
    list_display = ("label", "code", "business", "channel", "product", "campaign", "clicks")
    list_filter = ("channel", "business")
    search_fields = ("label", "code", "product__name", "campaign__name")
    readonly_fields = ("code", "clicks")


@admin.register(LinkClick)
class LinkClickAdmin(admin.ModelAdmin):
    list_display = ("link", "clicked_at", "referrer")
    list_filter = ("link__channel",)
    search_fields = ("link__code", "link__label", "referrer", "user_agent")
