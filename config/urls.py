from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from core import views as core_views
from marketing import views as marketing_views

handler404 = "core.views.handler404"
handler500 = "core.views.handler500"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", core_views.landing, name="landing"),
    path("accounts/", include("accounts.urls")),
    path("business/", include("business.urls")),
    path("store/", include("business.storefront_urls")),
    path("catalog/", include("catalog.urls")),
    path("marketing/", include("marketing.urls")),
    path("journey/", include("journey.urls")),
    path("orders/", include("orders.urls")),
    path("dashboard/", include("analytics.urls")),
    path("go/<str:code>/", marketing_views.track_redirect, name="go"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
