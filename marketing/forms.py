from django import forms

from catalog.models import Product
from core.constants import CHANNEL_CHOICES
from core.forms import BootstrapFormMixin

from .generators import TONES
from .models import AdCopy, Campaign, TrackedLink

DATETIME_FORMATS = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]


def _limit_to_business(form, business):
    if "product" in form.fields:
        form.fields["product"].queryset = Product.objects.filter(business=business)
    if "campaign" in form.fields:
        form.fields["campaign"].queryset = Campaign.objects.filter(business=business)


class CampaignForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Campaign
        fields = ("name", "description", "channel", "start_at", "end_at", "products")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "start_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "end_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "products": forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("start_at", "end_at"):
            self.fields[name].input_formats = DATETIME_FORMATS
        self.fields["products"].queryset = Product.objects.filter(business=business)

    def clean(self):
        data = super().clean()
        start, end = data.get("start_at"), data.get("end_at")
        if start and end and end <= start:
            raise forms.ValidationError("The campaign must end after it starts.")
        return data


class AdCopyForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = AdCopy
        fields = ("product", "campaign", "channel", "caption", "hashtags", "promo_text")
        widgets = {
            "caption": forms.Textarea(attrs={"rows": 6, "data-counter": 2200}),
            "hashtags": forms.TextInput(attrs={"data-counter": 500}),
            "promo_text": forms.Textarea(attrs={"rows": 3, "data-counter": 500}),
        }

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)
        _limit_to_business(self, business)


class TrackedLinkForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TrackedLink
        fields = ("label", "channel", "product", "campaign")
        help_texts = {
            "product": "Leave empty to send visitors to your storefront.",
        }

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)
        _limit_to_business(self, business)


class GenerateForm(BootstrapFormMixin, forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.none())
    channel = forms.ChoiceField(choices=CHANNEL_CHOICES)
    tone = forms.ChoiceField(choices=TONES)
    use_ai = forms.BooleanField(
        required=False, initial=True, label="Use Claude AI when an API key is configured"
    )

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(business=business, is_active=True)
