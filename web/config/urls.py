from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.dashboard.views import health_check_view

urlpatterns = [
    path("health/", health_check_view, name="health"),
    path("i18n/", include("django.conf.urls.i18n")),
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("organizations/", include("apps.organizations.urls")),
    path("customers/", include("apps.customers.urls")),
    path("leads/", include("apps.leads.urls")),
    path("sales/", include("apps.sales.urls")),
    path("activities/", include("apps.activities.urls")),
    path("tasks/", include("apps.tasks.urls")),
    path("", include("apps.dashboard.urls")),
    # Targeted API routes
    path("api/v1/leads/", include("apps.leads.api_urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="api-docs",
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
