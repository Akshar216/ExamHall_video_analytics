import os
import uuid
import json
import logging
from datetime import datetime
from django.conf import settings
from django.http import FileResponse, Http404
from django.db.models import Avg, Count, Q
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view
from apps.accounts.permissions import IsInvestigator
from apps.videos.models import Video, ExamHall, Camera
from apps.incidents.models import Incident
from services.report_generation import ReportGeneratorService
from .models import IncidentReport, ReportFormat, ReportStatus
from .serializers import IncidentReportSerializer, ReportGenerateRequestSerializer

logger = logging.getLogger(__name__)


@extend_schema_view(
    list=extend_schema(summary="List generated examination audit reports"),
    retrieve=extend_schema(summary="Get report metadata and metrics"),
)
class IncidentReportViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for generating, searching, and downloading official examination audit reports.
    """
    queryset = IncidentReport.objects.select_related(
        'video', 'exam_hall', 'camera', 'generated_by'
    ).all()
    serializer_class = IncidentReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['format', 'status', 'video', 'exam_hall', 'camera']
    search_fields = ['report_number', 'title', 'summary']
    ordering_fields = ['created_at', 'report_number']

    @extend_schema(
        summary="Generate a new official examination incident audit report (PDF or JSON)",
        request=ReportGenerateRequestSerializer,
        responses={201: IncidentReportSerializer},
    )
    @action(detail=False, methods=['post'], permission_classes=[IsInvestigator])
    def generate(self, request):
        serializer = ReportGenerateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        video_id = data.get('video_id')
        exam_hall_id = data.get('exam_hall_id')
        camera_id = data.get('camera_id')
        incident_ids = data.get('incident_ids', [])
        report_format = data.get('format', 'PDF').upper()
        title = data.get('title', 'Examination Irregularity Assessment Report')
        user_summary = data.get('summary', '')
        min_risk = data.get('min_risk', 0)
        severities = data.get('severities', [])

        # Query incidents
        incidents_qs = Incident.objects.select_related('video', 'exam_hall', 'camera').all()
        video_obj = None
        exam_hall_obj = None
        camera_obj = None

        if incident_ids:
            incidents_qs = incidents_qs.filter(id__in=incident_ids)
        else:
            if video_id:
                incidents_qs = incidents_qs.filter(video_id=video_id)
                video_obj = Video.objects.filter(id=video_id).first()
                if video_obj:
                    exam_hall_obj = video_obj.exam_hall
                    camera_obj = video_obj.camera
            if exam_hall_id:
                incidents_qs = incidents_qs.filter(exam_hall_id=exam_hall_id)
                exam_hall_obj = ExamHall.objects.filter(id=exam_hall_id).first()
            if camera_id:
                incidents_qs = incidents_qs.filter(camera_id=camera_id)
                camera_obj = Camera.objects.filter(id=camera_id).first()

        if min_risk > 0:
            incidents_qs = incidents_qs.filter(risk_score__gte=min_risk)
        if severities:
            incidents_qs = incidents_qs.filter(severity__in=severities)

        incidents_list = list(incidents_qs.order_by('-risk_score', 'start_timestamp'))

        # Metrics computation
        total_incidents = len(incidents_list)
        critical_count = sum(1 for i in incidents_list if i.severity == 'CRITICAL')
        high_count = sum(1 for i in incidents_list if i.severity == 'HIGH')
        med_count = sum(1 for i in incidents_list if i.severity == 'MEDIUM')
        low_count = sum(1 for i in incidents_list if i.severity == 'LOW')
        avg_risk = round(sum(i.risk_score for i in incidents_list) / total_incidents, 1) if total_incidents > 0 else 0.0

        metrics = {
            'total_incidents': total_incidents,
            'critical_incidents': critical_count,
            'high_incidents': high_count,
            'medium_incidents': med_count,
            'low_incidents': low_count,
            'average_risk_score': avg_risk,
        }

        # Formulate Report Number
        now_str = datetime.now().strftime('%Y%m%d%H%M%S')
        report_number = f"REP-{now_str}-{uuid.uuid4().hex[:4].upper()}"

        # Default narrative summary if not provided
        if not user_summary:
            if total_incidents == 0:
                user_summary = "CCTV video analytics verified no suspicious irregularities during this examination period."
            else:
                user_summary = (
                    f"Automated CCTV AI analytics detected {total_incidents} suspicious event(s) "
                    f"with {critical_count} critical-risk and {high_count} high-risk flags requiring disciplinary verification."
                )

        # Build report payload for generator service
        report_payload = {
            'report_number': report_number,
            'title': title,
            'exam_hall_name': exam_hall_obj.name if exam_hall_obj else (video_obj.exam_hall.name if video_obj and video_obj.exam_hall else "All Examination Halls"),
            'camera_code': camera_obj.camera_code if camera_obj else (video_obj.camera.camera_code if video_obj and video_obj.camera else "All CCTV Cameras"),
            'video_filename': video_obj.original_filename if video_obj else "Multi-Video Session",
            'generated_by_name': request.user.get_full_name() or request.user.username,
            'ai_engine_version': 'RF-DETR + SAM2 (v2.4.0)',
            'summary': user_summary,
            'metrics': metrics,
            'incidents': [
                {
                    'id': str(i.id),
                    'incident_type': i.incident_type,
                    'severity': i.severity,
                    'risk_score': i.risk_score,
                    'confidence': i.confidence,
                    'start_timestamp': i.start_timestamp,
                    'end_timestamp': i.end_timestamp,
                    'duration': i.duration,
                    'status': i.status,
                    'description': i.description,
                    'notes': i.reviewer_notes,
                }
                for i in incidents_list
            ],
        }

        # File creation path
        file_ext = '.pdf' if report_format == 'PDF' else '.json'
        rel_file_path = os.path.join('reports', f"{report_number}{file_ext}")
        abs_file_path = os.path.join(settings.MEDIA_ROOT, rel_file_path)

        try:
            if report_format == 'PDF':
                ReportGeneratorService.generate_pdf_report(report_payload, abs_file_path)
            else:
                ReportGeneratorService.generate_json_report(report_payload, abs_file_path)

            safe_filter_params = json.loads(json.dumps(data, default=str))

            report = IncidentReport.objects.create(
                report_number=report_number,
                title=title,
                video=video_obj,
                exam_hall=exam_hall_obj,
                camera=camera_obj,
                generated_by=request.user,
                format=ReportFormat.PDF if report_format == 'PDF' else ReportFormat.JSON,
                file=rel_file_path,
                status=ReportStatus.GENERATED,
                summary=user_summary,
                metrics=metrics,
                filter_params=safe_filter_params,
            )

            return Response(
                {
                    '_message': 'Incident report generated successfully.',
                    'report': IncidentReportSerializer(report, context={'request': request}).data,
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:
            logger.exception("Error in report generation view: %s", e)
            return Response(
                {'error': f"Failed to generate report: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @extend_schema(summary="Download official PDF or JSON report file")
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        report = self.get_object()
        if not report.file or not os.path.exists(report.file.path):
            raise Http404("Report file is not available on disk.")

        content_type = 'application/pdf' if report.format == ReportFormat.PDF else 'application/json'
        ext = 'pdf' if report.format == ReportFormat.PDF else 'json'

        response = FileResponse(open(report.file.path, 'rb'), content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{report.report_number}.{ext}"'
        return response
