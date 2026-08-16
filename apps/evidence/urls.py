from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EvidenceClipViewSet

router = DefaultRouter()
router.register(r'', EvidenceClipViewSet, basename='evidence')

urlpatterns = [
    path('', include(router.urls)),
]
