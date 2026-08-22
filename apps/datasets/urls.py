from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DatasetViewSet

router = DefaultRouter()
router.register(r'', DatasetViewSet, basename='datasets')

urlpatterns = [
    path('', include(router.urls)),
]
