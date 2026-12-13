import re

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.core.paginator import Paginator
from django.utils.text import slugify

MAX_IMAGE_BYTES = 3 * 1024 * 1024


def unique_slugify(instance, value, queryset=None, field="slug", max_length=50):
    base = slugify(value)[:max_length].strip("-") or "item"
    queryset = queryset if queryset is not None else instance.__class__.objects.all()
    if instance.pk:
        queryset = queryset.exclude(pk=instance.pk)
    slug = base
    counter = 2
    while queryset.filter(**{field: slug}).exists():
        suffix = f"-{counter}"
        slug = f"{base[: max_length - len(suffix)]}{suffix}"
        counter += 1
    return slug


def paginate(request, queryset, per_page=10):
    page_obj = Paginator(queryset, per_page).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    encoded = params.urlencode()
    page_obj.query_string = f"{encoded}&" if encoded else ""
    return page_obj


def normalize_msisdn(raw):
    # Accepts 07xx/01xx, 7xx/1xx, +254..., 254... and returns 2547xxxxxxxx / 2541xxxxxxxx
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("0") and len(digits) == 10:
        digits = "254" + digits[1:]
    elif len(digits) == 9 and digits[0] in "17":
        digits = "254" + digits
    if not re.fullmatch(r"254[17]\d{8}", digits):
        raise ValueError("Enter a valid Safaricom number, e.g. 0712345678.")
    return digits


def validate_image_upload(file):
    if isinstance(file, UploadedFile) and file.size > MAX_IMAGE_BYTES:
        raise ValidationError("Image must be 3 MB or smaller.")
    return file
