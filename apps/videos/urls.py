from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ExamHallViewSet, CameraViewSet, VideoViewSet

router = DefaultRouter()
router.register(r'halls', ExamHallViewSet, basename='exam-halls')
router.register(r'cameras', CameraViewSet, basename='cameras')
router.register(r'', VideoViewSet, basename='videos')

urlpatterns = [
    path('', include(router.urls)),
]
