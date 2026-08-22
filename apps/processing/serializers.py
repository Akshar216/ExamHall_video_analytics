from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from apps.videos.serializers import VideoListSerializer
from .models import ProcessingJob


class ProcessingJobListSerializer(serializers.ModelSerializer):
    """List view serializer for video analysis processing jobs."""
    video_filename = serializers.CharField(source='video.original_filename', read_only=True)
    video_id = serializers.UUIDField(source='video.id', read_only=True)
    requested_by_name = serializers.CharField(source='requested_by.get_full_name', read_only=True, default='')

    class Meta:
        model = ProcessingJob
        fields = [
            'id',
            'video_id',
            'video_filename',
            'requested_by',
            'requested_by_name',
            'status',
            'progress_percentage',
            'start_time',
            'end_time',
            'ai_engine_version',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class ProcessingJobDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for a processing job."""
    video = VideoListSerializer(read_only=True)
    requested_by = UserSerializer(read_only=True)
    detections_count = serializers.IntegerField(source='detections.count', read_only=True)
    incidents_count = serializers.IntegerField(source='incidents.count', read_only=True)

    class Meta:
        model = ProcessingJob
        fields = [
            'id',
            'video',
            'requested_by',
            'status',
            'start_time',
            'end_time',
            'progress_percentage',
            'error_message',
            'ai_engine_version',
            'processing_configuration',
            'execution_metrics',
            'logs',
            'detections_count',
            'incidents_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields
