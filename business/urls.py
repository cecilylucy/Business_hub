from django.urls import path

from . import views

app_name = "business"

urlpatterns = [
    path("", views.profile_detail, name="profile"),
    path("create/", views.profile_create, name="create"),
    path("edit/", views.profile_update, name="update"),
]
