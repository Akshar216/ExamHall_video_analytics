from django.urls import path
from . import views
from django.views.generic import TemplateView


urlpatterns = [
    path('', views.login_view, name='login'), # Makes Login the default page
    path('signup/', views.signup_view, name='signup'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('reports/', TemplateView.as_view(template_name='reports.html'), name='reports'),
    path('settings/', TemplateView.as_view(template_name='settings.html'), name='settings'),
    path('logout/', views.logout_user, name='logout'), # Added a logout route
]