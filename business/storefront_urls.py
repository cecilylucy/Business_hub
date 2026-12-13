from django.urls import path

from . import storefront_views as views

app_name = "store"

urlpatterns = [
    path("<slug:slug>/", views.store_home, name="home"),
    path("<slug:slug>/thanks/", views.store_thanks, name="thanks"),
    path("<slug:slug>/product/<slug:product_slug>/", views.store_product, name="product"),
]
