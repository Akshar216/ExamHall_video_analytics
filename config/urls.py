from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # OpenAPI / Swagger Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # Application API Endpoints
    path('api/auth/', include('apps.accounts.urls')),
    path('api/videos/', include('apps.videos.urls')),
    path('api/jobs/', include('apps.processing.urls')),
    path('api/detections/', include('apps.detections.urls')),
    path('api/incidents/', include('apps.incidents.urls')),
    path('api/evidence/', include('apps.evidence.urls')),
    path('api/reports/', include('apps.reports.urls')),
    path('api/datasets/', include('apps.datasets.urls')),
    path('api/', include('apps.dashboard.urls')),
]

# Serve media files in development / offline environment
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
