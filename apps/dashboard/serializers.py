from rest_framework import serializers


class DashboardSummaryVideoMetricsSerializer(serializers.Serializer):
    total_videos = serializers.IntegerField()
    completed = serializers.IntegerField()
    processing = serializers.IntegerField()
    queued = serializers.IntegerField()
    failed = serializers.IntegerField()


class DashboardSummaryJobMetricsSerializer(serializers.Serializer):
    total_jobs = serializers.IntegerField()
    completed = serializers.IntegerField()
    active = serializers.IntegerField()
    failed = serializers.IntegerField()


class DashboardSummaryIncidentMetricsSerializer(serializers.Serializer):
    total_incidents = serializers.IntegerField()
    critical_count = serializers.IntegerField()
    high_count = serializers.IntegerField()
    medium_count = serializers.IntegerField()
    low_count = serializers.IntegerField()
    average_risk_score = serializers.FloatField()
    by_type = serializers.DictField()
    by_status = serializers.DictField()


class DashboardSummaryResponseSerializer(serializers.Serializer):
    video_metrics = DashboardSummaryVideoMetricsSerializer()
    job_metrics = DashboardSummaryJobMetricsSerializer()
    incident_metrics = DashboardSummaryIncidentMetricsSerializer()
    total_detections = serializers.IntegerField()
    recent_incidents = serializers.ListField(child=serializers.DictField())


class DashboardAnalyticsResponseSerializer(serializers.Serializer):
    exam_halls = serializers.ListField(child=serializers.DictField())
    cameras = serializers.ListField(child=serializers.DictField())
    trend_daily = serializers.ListField(child=serializers.DictField())


class TimelineEventSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    timestamp_seconds = serializers.FloatField()
    end_timestamp_seconds = serializers.FloatField()
    timestamp_formatted = serializers.CharField()
    duration_seconds = serializers.FloatField()
    incident_type = serializers.CharField()
    incident_type_display = serializers.CharField()
    severity = serializers.CharField()
    risk_score = serializers.IntegerField()
    confidence = serializers.FloatField()
    description = serializers.CharField()
    status = serializers.CharField()
    exam_hall = serializers.CharField(allow_null=True)
    camera = serializers.CharField(allow_null=True)
    target_location = serializers.CharField()
    has_evidence_clip = serializers.BooleanField()
    evidence_clip_url = serializers.CharField(allow_null=True)


class TimelineResponseSerializer(serializers.Serializer):
    total_events = serializers.IntegerField()
    timeline = TimelineEventSerializer(many=True)


class HeatmapPointSerializer(serializers.Serializer):
    x = serializers.IntegerField()
    y = serializers.IntegerField()
    intensity = serializers.FloatField()
    event_count = serializers.IntegerField()
    average_confidence = serializers.FloatField()
    location_label = serializers.CharField()
    detection_types = serializers.ListField(child=serializers.CharField())


class HeatmapResponseSerializer(serializers.Serializer):
    grid_size = serializers.IntegerField()
    total_points = serializers.IntegerField()
    points = HeatmapPointSerializer(many=True)
