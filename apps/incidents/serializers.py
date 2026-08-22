from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from apps.detections.serializers import DetectionSerializer
from .models import Incident, IncidentStatus, IncidentSeverity, IncidentType


class IncidentListSerializer(serializers.ModelSerializer):
    """Compact serializer for incident lists."""
    video_filename = serializers.CharField(source='video.original_filename', read_only=True)
    exam_hall_name = serializers.CharField(source='exam_hall.name', read_only=True, default=None)
    exam_hall_code = serializers.CharField(source='exam_hall.code', read_only=True, default=None)
    camera_code = serializers.CharField(source='camera.camera_code', read_only=True, default=None)
    has_evidence_clip = serializers.SerializerMethodField()

    class Meta:
        model = Incident
        fields = [
            'id',
            'video',
            'video_filename',
            'exam_hall',
            'exam_hall_code',
            'exam_hall_name',
            'camera',
            'camera_code',
            'incident_type',
            'severity',
            'risk_score',
            'start_timestamp',
            'end_timestamp',
            'duration',
            'confidence',
            'status',
            'has_evidence_clip',
            'created_at',
        ]
        read_only_fields = fields

    def get_has_evidence_clip(self, obj) -> bool:
        return hasattr(obj, 'evidence_clip') and obj.evidence_clip is not None


class IncidentDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for an Incident resource."""
    video_filename = serializers.CharField(source='video.original_filename', read_only=True)
    exam_hall_name = serializers.CharField(source='exam_hall.name', read_only=True, default=None)
    exam_hall_code = serializers.CharField(source='exam_hall.code', read_only=True, default=None)
    camera_code = serializers.CharField(source='camera.camera_code', read_only=True, default=None)
    reviewed_by_user = UserSerializer(source='reviewed_by', read_only=True)
    primary_detection = DetectionSerializer(read_only=True)
    related_detections = DetectionSerializer(many=True, read_only=True)
    evidence_clip_url = serializers.SerializerMethodField()

    class Meta:
        model = Incident
        fields = [
            'id',
            'video',
            'video_filename',
            'processing_job',
            'exam_hall',
            'exam_hall_code',
            'exam_hall_name',
            'camera',
            'camera_code',
            'incident_type',
            'severity',
            'risk_score',
            'start_timestamp',
            'end_timestamp',
            'duration',
            'confidence',
            'description',
            'status',
            'reviewer_notes',
            'reviewed_by',
            'reviewed_by_user',
            'reviewed_at',
            'primary_detection',
            'related_detections',
            'evidence_clip_url',
            'metadata',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id', 'video', 'processing_job', 'exam_hall', 'camera', 'incident_type',
            'severity', 'risk_score', 'start_timestamp', 'end_timestamp', 'duration',
            'confidence', 'created_at', 'updated_at'
        ]

    def get_evidence_clip_url(self, obj) -> str:
        if hasattr(obj, 'evidence_clip') and obj.evidence_clip and obj.evidence_clip.clip_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.evidence_clip.clip_file.url)
            return obj.evidence_clip.clip_file.url
        return ""


class IncidentReviewActionSerializer(serializers.Serializer):
    """Serializer for reviewer actions (confirm, dismiss, resolve)."""
    notes = serializers.CharField(required=False, default='', allow_blank=True)
