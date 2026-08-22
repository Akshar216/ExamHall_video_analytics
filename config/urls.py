from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

# Authentication & Dashboard template views
from apps.dashboard.template_views import (
    login_view, 
    signup_view, 
    dashboard_view, 
    analytics_view, 
    upload_view, 
    logout_user
)
from apps.accounts.views import request_otp_view, verify_otp_view, set_new_password_view
urlpatterns = [
    path('accounts/password/reset/', request_otp_view, name='account_reset_password'),
    path('accounts/password/verify/', verify_otp_view, name='verify_otp'),
    path('accounts/password/new/', set_new_password_view, name='set_new_password'),
# Admin & Allauth
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),

    # Frontend Template UI Routes (Clean root paths)
    path('', login_view, name='login'),
    path('signup/', signup_view, name='signup'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('analytics/', analytics_view, name='analytics'),
    path('upload/', upload_view, name='upload'),
    path('reports/', TemplateView.as_view(template_name='reports.html'), name='reports'),
    path('settings/', TemplateView.as_view(template_name='settings.html'), name='settings'),
    path('logout/', logout_user, name='logout'),
    
    # OpenAPI / Swagger Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # Backend API Endpoints (Prefixed with /api/)
    path('api/auth/', include('apps.accounts.urls')),
    path('api/videos/', include('apps.videos.urls')),
    path('api/jobs/', include('apps.processing.urls')),
    path('api/detections/', include('apps.detections.urls')),
    path('api/incidents/', include('apps.incidents.urls')),
    path('api/evidence/', include('apps.evidence.urls')),
    path('api/reports/', include('apps.reports.urls')),
    path('api/datasets/', include('apps.datasets.urls')),
    path('api/', include('apps.dashboard.urls')),

    path('login/admin/', auth_views.LoginView.as_view(template_name='login_admin.html'), name='login_admin'),
    path('login/investigator/', auth_views.LoginView.as_view(template_name='login_investigator.html'), name='login_investigator'),
    path('login/operator/', auth_views.LoginView.as_view(template_name='login_operator.html'), name='login_operator'),
]

# Serve media files in development / offline environment
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    if settings.STATICFILES_DIRS:
        urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])