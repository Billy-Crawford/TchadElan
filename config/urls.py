"""Routage principal de l'API TchadElan."""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.views import HealthCheckView

urlpatterns = [
    path("api/health/", HealthCheckView.as_view(), name="health-check"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/me/", include("apps.profiles.urls")),
    path("api/v1/orientation/", include("apps.orientation.urls")),
    path("api/v1/contacts/", include("apps.contacts.urls")),
    path("api/v1/chat/", include("apps.chat.urls")),
    path("api/v1/public/", include("apps.knowledge.public_urls")),
    path("api/v1/guides/", include("apps.knowledge.guides_urls")),
    path("api/v1/admin/contacts/", include("apps.contacts.admin_urls")),
    path("api/v1/admin/", include("apps.chat.admin_urls")),
    path("api/v1/admin/", include("apps.backoffice.urls")),
    path("api/v1/admin/", include("apps.knowledge.admin_urls")),
]

if getattr(settings, "ENABLE_DJANGO_ADMIN", False):
    urlpatterns.insert(0, path("admin/", admin.site.urls))

if getattr(settings, "ENABLE_API_DOCS", False):
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    ]
