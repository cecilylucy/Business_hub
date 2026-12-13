from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.urls import reverse

from business.utils import business_required, owned_or_404
from core.shortcuts import confirm_delete, form_page
from core.utils import paginate

from .forms import CategoryForm, ProductForm
from .models import Category, Product


@business_required
def category_list(request):
    categories = Category.objects.filter(business=request.business).annotate(
        product_count=Count("products")
    )
    query = request.GET.get("q", "").strip()
    if query:
        categories = categories.filter(Q(name__icontains=query) | Q(description__icontains=query))
    context = {"page_obj": paginate(request, categories.order_by("name"), 12), "q": query}
    return render(request, "catalog/category_list.html", context)


@business_required
def category_create(request):
    form = CategoryForm(request.POST or None, business=request.business)
    if request.method == "POST" and form.is_valid():
        category = form.save(commit=False)
        category.business = request.business
        category.save()
        messages.success(request, "Category created.")
        return redirect("catalog:category_list")
    return form_page(request, form, "New category", reverse("catalog:category_list"))


@business_required
def category_update(request, pk):
    category = owned_or_404(Category, request, pk=pk)
    form = CategoryForm(request.POST or None, instance=category, business=request.business)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category updated.")
        return redirect("catalog:category_list")
    return form_page(request, form, f"Edit {category.name}", reverse("catalog:category_list"))


@business_required
def category_delete(request, pk):
    category = owned_or_404(Category, request, pk=pk)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Category deleted.")
        return redirect("catalog:category_list")
    return confirm_delete(
        request,
        category,
        reverse("catalog:category_list"),
        "Products in this category are kept but become uncategorized.",
    )


@business_required
def product_list(request):
    products = Product.objects.filter(business=request.business).select_related("category")
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    state = request.GET.get("state", "")
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category.isdigit():
        products = products.filter(category_id=category)
    if state == "active":
        products = products.filter(is_active=True)
    elif state == "inactive":
        products = products.filter(is_active=False)
    elif state == "out":
        products = products.filter(stock=0)
    context = {
        "page_obj": paginate(request, products.order_by("-created_at"), 10),
        "categories": Category.objects.filter(business=request.business),
        "q": query,
        "category": category,
        "state": state,
    }
    return render(request, "catalog/product_list.html", context)


@business_required
def product_create(request):
    form = ProductForm(request.POST or None, request.FILES or None, business=request.business)
    if request.method == "POST" and form.is_valid():
        product = form.save(commit=False)
        product.business = request.business
        product.save()
        messages.success(request, "Product created.")
        return redirect("catalog:product_detail", pk=product.pk)
    return form_page(request, form, "New product", reverse("catalog:product_list"))


@business_required
def product_detail(request, pk):
    product = owned_or_404(Product.objects.select_related("category", "business"), request, pk=pk)
    context = {
        "product": product,
        "links": product.tracked_links.all(),
        "copies": product.ad_copies.all()[:5],
        "inquiry_count": product.inquiries.count(),
        "storefront_url": request.build_absolute_uri(product.get_absolute_url()),
    }
    return render(request, "catalog/product_detail.html", context)


@business_required
def product_update(request, pk):
    product = owned_or_404(Product, request, pk=pk)
    form = ProductForm(
        request.POST or None, request.FILES or None, instance=product, business=request.business
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Product updated.")
        return redirect("catalog:product_detail", pk=product.pk)
    return form_page(
        request, form, f"Edit {product.name}", reverse("catalog:product_detail", args=[product.pk])
    )


@business_required
def product_delete(request, pk):
    product = owned_or_404(Product, request, pk=pk)
    if request.method == "POST":
        product.delete()
        messages.success(request, "Product deleted.")
        return redirect("catalog:product_list")
    return confirm_delete(
        request,
        product,
        reverse("catalog:product_detail", args=[product.pk]),
        "Past orders keep their line items. Tracked links and inquiries lose the product link.",
    )
