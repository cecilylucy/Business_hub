from django import forms
from django.forms import inlineformset_factory

from catalog.models import Product
from core.forms import BootstrapFormMixin
from core.utils import normalize_msisdn
from journey.models import Customer

from .models import Order, OrderItem


class OrderForm(BootstrapFormMixin, forms.ModelForm):
    customer_name = forms.CharField(max_length=120)
    customer_phone = forms.CharField(max_length=20, help_text="e.g. 0712345678")

    field_order = ["customer_name", "customer_phone", "status", "delivery_address", "notes"]

    class Meta:
        model = Order
        fields = ("status", "delivery_address", "notes")
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)
        self.business = business
        customer = self.instance.customer if self.instance.pk else None
        if customer:
            self.fields["customer_name"].initial = customer.name
            self.fields["customer_phone"].initial = customer.phone

    def clean_customer_phone(self):
        try:
            return normalize_msisdn(self.cleaned_data["customer_phone"])
        except ValueError as exc:
            raise forms.ValidationError(str(exc))

    def save(self, commit=True):
        order = super().save(commit=False)
        name = self.cleaned_data["customer_name"].strip()
        customer, _ = Customer.objects.get_or_create(
            business=self.business,
            phone=self.cleaned_data["customer_phone"],
            defaults={"name": name},
        )
        if customer.name != name:
            customer.name = name
            customer.save(update_fields=["name"])
        order.business = self.business
        order.customer = customer
        if commit:
            order.save()
        return order


class OrderItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ("product", "quantity", "unit_price")

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(business=business)
        self.fields["product"].required = True
        self.fields["unit_price"].required = False
        self.fields["unit_price"].help_text = "Blank uses the product price"
        self.fields["quantity"].widget.attrs["min"] = "1"

    def clean(self):
        data = super().clean()
        product = data.get("product")
        if product and data.get("unit_price") is None:
            data["unit_price"] = product.price
        return data


OrderItemFormSet = inlineformset_factory(
    Order,
    OrderItem,
    form=OrderItemForm,
    fields=("product", "quantity", "unit_price"),
    extra=2,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
