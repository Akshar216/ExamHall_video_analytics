from rest_framework import serializers
from .models import Detection


class DetectionSerializer(serializers.ModelSerializer):
    """Serializer for individual frame-level AI detections."""
    video_filename = serializers.CharField(source='video.original_filename', read_only=True)

    class Meta:
        model = Detection
        fields = [
            'id',
            'video',
            'video_filename',
            'processing_job',
            'detection_type',
            'confidence',
            'timestamp_seconds',
            'frame_number',
            'bounding_box',
            'tracking_id',
            'roi_label',
            'metadata',
            'created_at',
        ]
        read_only_fields = fields
