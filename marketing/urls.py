from django.urls import path

from . import views

app_name = "marketing"

urlpatterns = [
    path("campaigns/", views.campaign_list, name="campaign_list"),
    path("campaigns/new/", views.campaign_create, name="campaign_create"),
    path("campaigns/<int:pk>/", views.campaign_detail, name="campaign_detail"),
    path("campaigns/<int:pk>/edit/", views.campaign_update, name="campaign_update"),
    path("campaigns/<int:pk>/delete/", views.campaign_delete, name="campaign_delete"),
    path("copy/", views.adcopy_list, name="adcopy_list"),
    path("copy/generate/", views.adcopy_generate, name="adcopy_generate"),
    path("copy/new/", views.adcopy_create, name="adcopy_create"),
    path("copy/<int:pk>/", views.adcopy_detail, name="adcopy_detail"),
    path("copy/<int:pk>/edit/", views.adcopy_update, name="adcopy_update"),
    path("copy/<int:pk>/delete/", views.adcopy_delete, name="adcopy_delete"),
    path("links/", views.link_list, name="link_list"),
    path("links/new/", views.link_create, name="link_create"),
    path("links/<int:pk>/", views.link_detail, name="link_detail"),
    path("links/<int:pk>/edit/", views.link_update, name="link_update"),
    path("links/<int:pk>/delete/", views.link_delete, name="link_delete"),
]
