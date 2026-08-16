from rest_framework import serializers
from .models import EvidenceClip


class EvidenceClipSerializer(serializers.ModelSerializer):
    """Serializer for downloaded / streamed evidence clips."""
    video_filename = serializers.CharField(source='video.original_filename', read_only=True)
    incident_type = serializers.CharField(source='incident.incident_type', read_only=True)
    incident_risk = serializers.IntegerField(source='incident.risk_score', read_only=True)
    incident_severity = serializers.CharField(source='incident.severity', read_only=True)
    clip_url = serializers.SerializerMethodField()

    class Meta:
        model = EvidenceClip
        fields = [
            'id',
            'incident',
            'incident_type',
            'incident_risk',
            'incident_severity',
            'video',
            'video_filename',
            'start_time',
            'end_time',
            'duration',
            'clip_url',
            'file_size',
            'status',
            'error_message',
            'created_at',
        ]
        read_only_fields = fields

    def get_clip_url(self, obj) -> str:
        if obj.clip_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.clip_file.url)
            return obj.clip_file.url
        return ""
