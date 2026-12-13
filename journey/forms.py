from django import forms

from catalog.models import Product
from core.forms import BootstrapFormMixin
from core.utils import normalize_msisdn

from .models import Customer, FollowUp, Inquiry


class InquiryForm(BootstrapFormMixin, forms.ModelForm):
    customer_name = forms.CharField(max_length=120)
    customer_phone = forms.CharField(max_length=20, help_text="e.g. 0712345678")

    field_order = [
        "customer_name",
        "customer_phone",
        "product",
        "source_channel",
        "message",
        "status",
        "follow_up_date",
        "notes",
    ]

    class Meta:
        model = Inquiry
        fields = ("product", "source_channel", "message", "status", "follow_up_date", "notes")
        widgets = {
            "message": forms.Textarea(attrs={"rows": 3}),
            "notes": forms.Textarea(attrs={"rows": 3}),
            "follow_up_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)
        self.business = business
        self.fields["product"].queryset = Product.objects.filter(business=business)
        if self.instance.pk:
            self.fields["customer_name"].initial = self.instance.customer.name
            self.fields["customer_phone"].initial = self.instance.customer.phone

    def clean_customer_phone(self):
        try:
            return normalize_msisdn(self.cleaned_data["customer_phone"])
        except ValueError as exc:
            raise forms.ValidationError(str(exc))

    def save(self, commit=True):
        inquiry = super().save(commit=False)
        name = self.cleaned_data["customer_name"].strip()
        customer, _ = Customer.objects.get_or_create(
            business=self.business,
            phone=self.cleaned_data["customer_phone"],
            defaults={"name": name},
        )
        if customer.name != name:
            customer.name = name
            customer.save(update_fields=["name"])
        inquiry.business = self.business
        inquiry.customer = customer
        if commit:
            inquiry.save()
        return inquiry


class FollowUpForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = FollowUp
        fields = ("note",)
        widgets = {"note": forms.Textarea(attrs={"rows": 2, "placeholder": "Add a follow-up note"})}
        labels = {"note": ""}
