from django.urls import path

from . import views

app_name = "journey"

urlpatterns = [
    path("inquiries/", views.inquiry_list, name="inquiry_list"),
    path("inquiries/new/", views.inquiry_create, name="inquiry_create"),
    path("inquiries/<int:pk>/", views.inquiry_detail, name="inquiry_detail"),
    path("inquiries/<int:pk>/edit/", views.inquiry_update, name="inquiry_update"),
    path("inquiries/<int:pk>/delete/", views.inquiry_delete, name="inquiry_delete"),
    path("inquiries/<int:pk>/status/", views.inquiry_status, name="inquiry_status"),
    path("inquiries/<int:pk>/convert/", views.inquiry_convert, name="inquiry_convert"),
]
