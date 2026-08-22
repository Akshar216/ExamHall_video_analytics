from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from .models import IncidentReport, ReportFormat


class IncidentReportSerializer(serializers.ModelSerializer):
    """Serializer for viewing generated reports."""
    generated_by_name = serializers.CharField(source='generated_by.get_full_name', read_only=True, default='')
    video_filename = serializers.CharField(source='video.original_filename', read_only=True, default=None)
    exam_hall_name = serializers.CharField(source='exam_hall.name', read_only=True, default=None)
    camera_code = serializers.CharField(source='camera.camera_code', read_only=True, default=None)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = IncidentReport
        fields = [
            'id',
            'report_number',
            'title',
            'video',
            'video_filename',
            'exam_hall',
            'exam_hall_name',
            'camera',
            'camera_code',
            'generated_by',
            'generated_by_name',
            'format',
            'status',
            'summary',
            'metrics',
            'filter_params',
            'download_url',
            'created_at',
        ]
        read_only_fields = fields

    def get_download_url(self, obj) -> str:
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(f"/api/reports/{obj.id}/download/")
            return f"/api/reports/{obj.id}/download/"
        return ""


class ReportGenerateRequestSerializer(serializers.Serializer):
    """Serializer for requesting report compilation."""
    video_id = serializers.UUIDField(required=False, allow_null=True)
    exam_hall_id = serializers.UUIDField(required=False, allow_null=True)
    camera_id = serializers.UUIDField(required=False, allow_null=True)
    incident_ids = serializers.ListField(child=serializers.UUIDField(), required=False, default=list)
    format = serializers.ChoiceField(choices=['PDF', 'JSON'], default='PDF')
    title = serializers.CharField(required=False, default="Examination Irregularity Assessment Report")
    summary = serializers.CharField(required=False, default='', allow_blank=True)
    min_risk = serializers.IntegerField(required=False, default=0, min_value=0, max_value=100)
    severities = serializers.ListField(child=serializers.CharField(), required=False, default=list)
