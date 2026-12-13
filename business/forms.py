from django import forms
from django.forms import inlineformset_factory

from core.constants import CHANNEL_CHOICES
from core.forms import BootstrapFormMixin
from core.utils import normalize_msisdn, validate_image_upload

from .models import BusinessProfile, OpeningHour


class BusinessProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = BusinessProfile
        fields = (
            "name",
            "tagline",
            "description",
            "logo",
            "banner",
            "phone",
            "whatsapp",
            "email",
            "address",
            "city",
            "latitude",
            "longitude",
            "return_policy",
            "delivery_policy",
            "payment_policy",
            "instagram_url",
            "tiktok_url",
            "facebook_url",
            "is_published",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "return_policy": forms.Textarea(attrs={"rows": 3}),
            "delivery_policy": forms.Textarea(attrs={"rows": 3}),
            "payment_policy": forms.Textarea(attrs={"rows": 3}),
            "latitude": forms.NumberInput(attrs={"step": "any"}),
            "longitude": forms.NumberInput(attrs={"step": "any"}),
        }
        labels = {"is_published": "Storefront is public"}

    def clean_logo(self):
        return validate_image_upload(self.cleaned_data.get("logo"))

    def clean_banner(self):
        return validate_image_upload(self.cleaned_data.get("banner"))

    def clean(self):
        data = super().clean()
        if bool(data.get("latitude") is None) != bool(data.get("longitude") is None):
            raise forms.ValidationError("Provide both latitude and longitude, or leave both empty.")
        return data


class OpeningHourForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = OpeningHour
        fields = ("opens", "closes", "is_closed")
        widgets = {
            "opens": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "closes": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        }

    def clean(self):
        data = super().clean()
        if not data.get("is_closed"):
            opens, closes = data.get("opens"), data.get("closes")
            if not opens or not closes:
                raise forms.ValidationError(
                    "Set opening and closing times, or mark the day as closed."
                )
            if closes <= opens:
                raise forms.ValidationError("Closing time must be after opening time.")
        return data


OpeningHourFormSet = inlineformset_factory(
    BusinessProfile,
    OpeningHour,
    form=OpeningHourForm,
    fields=("opens", "closes", "is_closed"),
    extra=0,
    can_delete=False,
)


class PublicInquiryForm(BootstrapFormMixin, forms.Form):
    name = forms.CharField(max_length=120)
    phone = forms.CharField(max_length=20, label="Phone / WhatsApp number")
    message = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), max_length=1000)
    channel = forms.ChoiceField(choices=CHANNEL_CHOICES, label="Where did you find us?")
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean_phone(self):
        try:
            return normalize_msisdn(self.cleaned_data["phone"])
        except ValueError:
            raise forms.ValidationError("Enter a valid Kenyan number, e.g. 0712345678.")
