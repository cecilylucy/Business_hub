from django.shortcuts import render


def form_page(request, form, title, cancel_url, submit_label="Save", subtitle=""):
    context = {
        "form": form,
        "title": title,
        "cancel_url": cancel_url,
        "submit_label": submit_label,
        "subtitle": subtitle,
    }
    return render(request, "partials/form_page.html", context)


def confirm_delete(request, obj, cancel_url, warning=""):
    context = {"object": obj, "cancel_url": cancel_url, "warning": warning}
    return render(request, "partials/confirm_delete.html", context)
