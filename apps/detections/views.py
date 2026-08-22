from rest_framework import viewsets, permissions
import django_filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from .models import Detection
from .serializers import DetectionSerializer


class DetectionFilter(django_filters.FilterSet):
    min_confidence = django_filters.NumberFilter(field_name='confidence', lookup_expr='gte')
    start_time = django_filters.NumberFilter(field_name='timestamp_seconds', lookup_expr='gte')
    end_time = django_filters.NumberFilter(field_name='timestamp_seconds', lookup_expr='lte')

    class Meta:
        model = Detection
        fields = [
            'video',
            'processing_job',
            'detection_type',
            'tracking_id',
            'roi_label',
            'frame_number',
            'min_confidence',
            'start_time',
            'end_time',
        ]


@extend_schema_view(
    list=extend_schema(summary="List and filter raw AI detections"),
    retrieve=extend_schema(summary="Get specific detection details with bounding box"),
)
class DetectionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for retrieving raw AI frame detections with bounding boxes and temporal tracking.
    """
    queryset = Detection.objects.select_related('video', 'processing_job').all()
    serializer_class = DetectionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = DetectionFilter
    search_fields = ['roi_label', 'tracking_id', 'video__original_filename']
    ordering_fields = ['timestamp_seconds', 'confidence', 'frame_number', 'created_at']
