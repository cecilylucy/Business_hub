from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.order_list, name="order_list"),
    path("new/", views.order_create, name="order_create"),
    path("<int:pk>/", views.order_detail, name="order_detail"),
    path("<int:pk>/edit/", views.order_update, name="order_update"),
    path("<int:pk>/delete/", views.order_delete, name="order_delete"),
    path("<int:pk>/status/", views.order_status, name="order_status"),
    path("<int:pk>/mark-paid/", views.order_mark_paid, name="order_mark_paid"),
    path("<int:pk>/pay/", views.order_pay, name="order_pay"),
    path("payments/<int:payment_id>/status/", views.payment_status, name="payment_status"),
    path("mpesa/callback/", views.mpesa_callback, name="mpesa_callback"),
    path("mpesa/simulate/", views.mpesa_simulate, name="mpesa_simulate"),
]
