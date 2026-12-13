from django.http import HttpResponseServerError
from django.shortcuts import render
from django.template.loader import render_to_string


def landing(request):
    return render(request, "landing.html")


def handler404(request, exception):
    return render(request, "404.html", status=404)


def handler500(request):
    return HttpResponseServerError(render_to_string("500.html"))
