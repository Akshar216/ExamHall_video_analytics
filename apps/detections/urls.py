from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DetectionViewSet

router = DefaultRouter()
router.register(r'', DetectionViewSet, basename='detections')

urlpatterns = [
    path('', include(router.urls)),
]
