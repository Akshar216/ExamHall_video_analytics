import math
from datetime import timedelta
from django.db.models import Count, Avg, Max, Min, Q
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from drf_spectacular.utils import extend_schema, OpenApiParameter

from apps.videos.models import Video, ExamHall, Camera, VideoProcessingStatus
from apps.processing.models import ProcessingJob, JobStatus
from apps.detections.models import Detection, DetectionType
from apps.incidents.models import Incident, IncidentSeverity, IncidentType, IncidentStatus
from apps.incidents.serializers import IncidentListSerializer
from .serializers import (
    DashboardSummaryResponseSerializer,
    DashboardAnalyticsResponseSerializer,
    TimelineResponseSerializer,
    HeatmapResponseSerializer,
)


class DashboardSummaryView(APIView):
    """
    Returns executive KPI metrics and summary figures for the main analytics dashboard.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Get aggregate summary statistics and KPI metrics",
        responses={200: DashboardSummaryResponseSerializer}
    )
    def get(self, request):
        # Videos Stats
        total_videos = Video.objects.count()
        videos_by_status = dict(
            Video.objects.values('processing_status')
            .annotate(count=Count('id'))
            .values_list('processing_status', 'count')
        )

        # Processing Jobs Stats
        total_jobs = ProcessingJob.objects.count()
        completed_jobs = ProcessingJob.objects.filter(status=JobStatus.COMPLETED).count()
        failed_jobs = ProcessingJob.objects.filter(status=JobStatus.FAILED).count()
        active_jobs = ProcessingJob.objects.filter(status__in=[JobStatus.QUEUED, JobStatus.PROCESSING]).count()

        # Incidents Stats
        total_incidents = Incident.objects.count()
        incidents_by_severity = dict(
            Incident.objects.values('severity')
            .annotate(count=Count('id'))
            .values_list('severity', 'count')
        )
        incidents_by_type = dict(
            Incident.objects.values('incident_type')
            .annotate(count=Count('id'))
            .values_list('incident_type', 'count')
        )
        incidents_by_status = dict(
            Incident.objects.values('status')
            .annotate(count=Count('id'))
            .values_list('status', 'count')
        )

        critical_count = incidents_by_severity.get('CRITICAL', 0)
        high_count = incidents_by_severity.get('HIGH', 0)
        med_count = incidents_by_severity.get('MEDIUM', 0)
        low_count = incidents_by_severity.get('LOW', 0)

        avg_risk = Incident.objects.aggregate(avg=Avg('risk_score'))['avg'] or 0.0

        # Detections Count
        total_detections = Detection.objects.count()

        # Recent Incidents (Top 6 most severe / recent)
        recent_incidents = (
            Incident.objects.select_related('video', 'exam_hall', 'camera')
            .order_by('-risk_score', '-created_at')[:6]
        )
        recent_data = IncidentListSerializer(recent_incidents, many=True).data

        payload = {
            'video_metrics': {
                'total_videos': total_videos,
                'completed': videos_by_status.get('COMPLETED', 0),
                'processing': videos_by_status.get('PROCESSING', 0),
                'queued': videos_by_status.get('QUEUED', 0),
                'failed': videos_by_status.get('FAILED', 0),
            },
            'job_metrics': {
                'total_jobs': total_jobs,
                'completed': completed_jobs,
                'active': active_jobs,
                'failed': failed_jobs,
            },
            'incident_metrics': {
                'total_incidents': total_incidents,
                'critical_count': critical_count,
                'high_count': high_count,
                'medium_count': med_count,
                'low_count': low_count,
                'average_risk_score': round(avg_risk, 1),
                'by_type': incidents_by_type,
                'by_status': incidents_by_status,
            },
            'total_detections': total_detections,
            'recent_incidents': recent_data,
        }
        return Response(payload)


class DashboardAnalyticsView(APIView):
    """
    Returns advanced spatial-temporal analytics, hall-wise risk rankings, and trend data.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Get time-series, hall-wise and camera-wise analytics",
        responses={200: DashboardAnalyticsResponseSerializer}
    )
    def get(self, request):
        # Exam Hall Risk Breakdown
        hall_breakdown = (
            ExamHall.objects.annotate(
                incident_count=Count('incidents'),
                avg_risk=Avg('incidents__risk_score'),
                critical_count=Count('incidents', filter=Q(incidents__severity='CRITICAL')),
            )
            .values('id', 'code', 'name', 'incident_count', 'avg_risk', 'critical_count')
            .order_by('-incident_count')
        )

        # Camera Detection Counts
        camera_breakdown = (
            Camera.objects.annotate(
                incident_count=Count('incidents'),
                detection_count=Count('videos__detections'),
            )
            .values('id', 'camera_code', 'name', 'incident_count', 'detection_count')
            .order_by('-incident_count')[:10]
        )

        # Temporal Distribution of Incidents by Hour
        now = timezone.now()
        thirty_days_ago = now - timedelta(days=30)
        daily_trends = (
            Incident.objects.filter(created_at__gte=thirty_days_ago)
            .extra({'day': "date(created_at)"})
            .values('day')
            .annotate(count=Count('id'), avg_risk=Avg('risk_score'))
            .order_by('day')
        )

        return Response({
            'exam_halls': list(hall_breakdown),
            'cameras': list(camera_breakdown),
            'trend_daily': list(daily_trends),
        })


class TimelineView(APIView):
    """
    Returns chronological timeline events of suspicious activities for a video or hall.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Retrieve chronological event timeline",
        responses={200: TimelineResponseSerializer},
        parameters=[
            OpenApiParameter('video_id', type=str, description="Filter timeline by video UUID"),
            OpenApiParameter('exam_hall_id', type=str, description="Filter timeline by exam hall UUID"),
            OpenApiParameter('incident_type', type=str, description="Filter by irregularity type"),
            OpenApiParameter('severity', type=str, description="Filter by severity level"),
            OpenApiParameter('min_risk', type=int, description="Minimum risk score (0-100)"),
            OpenApiParameter('start_time', type=float, description="Start time in seconds"),
            OpenApiParameter('end_time', type=float, description="End time in seconds"),
        ]
    )
    def get(self, request):
        qs = Incident.objects.select_related('video', 'exam_hall', 'camera', 'evidence_clip').all()

        video_id = request.query_params.get('video_id')
        if video_id:
            qs = qs.filter(video_id=video_id)

        exam_hall_id = request.query_params.get('exam_hall_id')
        if exam_hall_id:
            qs = qs.filter(exam_hall_id=exam_hall_id)

        incident_type = request.query_params.get('incident_type')
        if incident_type:
            qs = qs.filter(incident_type=incident_type)

        severity = request.query_params.get('severity')
        if severity:
            qs = qs.filter(severity=severity)

        min_risk = request.query_params.get('min_risk')
        if min_risk:
            try:
                qs = qs.filter(risk_score__gte=int(min_risk))
            except ValueError:
                pass

        start_time = request.query_params.get('start_time')
        if start_time:
            try:
                qs = qs.filter(start_timestamp__gte=float(start_time))
            except ValueError:
                pass

        end_time = request.query_params.get('end_time')
        if end_time:
            try:
                qs = qs.filter(end_timestamp__lte=float(end_time))
            except ValueError:
                pass

        incidents = qs.order_by('start_timestamp')

        timeline_events = []
        for inc in incidents:
            start_sec = inc.start_timestamp
            end_sec = inc.end_timestamp
            mm = int(start_sec // 60)
            ss = int(start_sec % 60)
            time_formatted = f"{mm:02d}:{ss:02d}"

            has_clip = hasattr(inc, 'evidence_clip') and inc.evidence_clip is not None and bool(inc.evidence_clip.clip_file)
            clip_url = None
            if has_clip:
                clip_url = request.build_absolute_uri(inc.evidence_clip.clip_file.url)

            timeline_events.append({
                'id': inc.id,
                'timestamp_seconds': round(start_sec, 2),
                'end_timestamp_seconds': round(end_sec, 2),
                'timestamp_formatted': time_formatted,
                'duration_seconds': round(inc.duration, 2),
                'incident_type': inc.incident_type,
                'incident_type_display': inc.get_incident_type_display(),
                'severity': inc.severity,
                'risk_score': inc.risk_score,
                'confidence': round(inc.confidence, 4),
                'description': inc.description,
                'status': inc.status,
                'exam_hall': inc.exam_hall.code if inc.exam_hall else None,
                'camera': inc.camera.camera_code if inc.camera else None,
                'target_location': inc.metadata.get('target_seat') or inc.metadata.get('involved_seats') or 'General Area',
                'has_evidence_clip': has_clip,
                'evidence_clip_url': clip_url,
            })

        return Response({
            'total_events': len(timeline_events),
            'timeline': timeline_events,
        })


class HeatmapDataView(APIView):
    """
    Returns spatial detection density data for examination hall heatmap rendering.
    Aggregates bounding boxes into spatial grid coordinate bins.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Retrieve spatial 2D heatmap aggregation points",
        responses={200: HeatmapResponseSerializer},
        parameters=[
            OpenApiParameter('video_id', type=str, description="Filter heatmap by video UUID"),
            OpenApiParameter('camera_id', type=str, description="Filter heatmap by camera UUID"),
            OpenApiParameter('exam_hall_id', type=str, description="Filter heatmap by exam hall UUID"),
            OpenApiParameter('detection_type', type=str, description="Filter by detection type (e.g. MOBILE_PHONE)"),
            OpenApiParameter('time_start', type=float, description="Filter detections after timestamp (seconds)"),
            OpenApiParameter('time_end', type=float, description="Filter detections before timestamp (seconds)"),
            OpenApiParameter('grid_size', type=int, default=50, description="Binning pixel grid resolution (default: 50)"),
        ]
    )
    def get(self, request):
        qs = Detection.objects.all()

        video_id = request.query_params.get('video_id')
        if video_id:
            qs = qs.filter(video_id=video_id)

        camera_id = request.query_params.get('camera_id')
        if camera_id:
            qs = qs.filter(video__camera_id=camera_id)

        exam_hall_id = request.query_params.get('exam_hall_id')
        if exam_hall_id:
            qs = qs.filter(video__exam_hall_id=exam_hall_id)

        detection_type = request.query_params.get('detection_type')
        if detection_type:
            qs = qs.filter(detection_type=detection_type)

        time_start = request.query_params.get('time_start')
        if time_start:
            try:
                qs = qs.filter(timestamp_seconds__gte=float(time_start))
            except ValueError:
                pass

        time_end = request.query_params.get('time_end')
        if time_end:
            try:
                qs = qs.filter(timestamp_seconds__lte=float(time_end))
            except ValueError:
                pass

        # Exclude pure normal person detections if not explicitly requested so suspicious hotspots stand out
        if not detection_type:
            qs = qs.exclude(detection_type='PERSON')

        grid_size = 50
        try:
            grid_size = int(request.query_params.get('grid_size', 50))
            grid_size = max(20, min(grid_size, 200))
        except ValueError:
            pass

        # Aggregate detections into 2D spatial grid bins
        spatial_bins = {}
        for d in qs.only('bounding_box', 'confidence', 'roi_label', 'detection_type'):
            bbox = d.bounding_box or {}
            x = float(bbox.get('x', 0))
            y = float(bbox.get('y', 0))
            w = float(bbox.get('width', 0))
            h = float(bbox.get('height', 0))

            # Center point of detection
            cx = x + (w / 2.0)
            cy = y + (h / 2.0)

            # Snap to grid
            bin_x = int(round(cx / grid_size) * grid_size)
            bin_y = int(round(cy / grid_size) * grid_size)
            bin_key = (bin_x, bin_y)

            if bin_key not in spatial_bins:
                spatial_bins[bin_key] = {
                    'x': bin_x,
                    'y': bin_y,
                    'count': 0,
                    'confidence_sum': 0.0,
                    'roi_labels': set(),
                    'types': set(),
                }

            spatial_bins[bin_key]['count'] += 1
            spatial_bins[bin_key]['confidence_sum'] += d.confidence
            if d.roi_label:
                spatial_bins[bin_key]['roi_labels'].add(d.roi_label)
            if d.detection_type:
                spatial_bins[bin_key]['types'].add(d.detection_type)

        if not spatial_bins:
            return Response({
                'grid_size': grid_size,
                'total_points': 0,
                'points': [],
            })

        max_count = max(b['count'] for b in spatial_bins.values()) or 1

        points = []
        for b in spatial_bins.values():
            intensity = round(b['count'] / max_count, 3)
            avg_conf = round(b['confidence_sum'] / b['count'], 3)
            points.append({
                'x': b['x'],
                'y': b['y'],
                'intensity': intensity,
                'event_count': b['count'],
                'average_confidence': avg_conf,
                'location_label': list(b['roi_labels'])[0] if b['roi_labels'] else 'N/A',
                'detection_types': list(b['types']),
            })

        # Sort highest intensity first
        points.sort(key=lambda p: p['intensity'], reverse=True)

        return Response({
            'grid_size': grid_size,
            'total_points': len(points),
            'points': points,
        })
