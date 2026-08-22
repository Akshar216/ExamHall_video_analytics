import os
from django.utils import timezone
from django.conf import settings
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
import django_filters
from drf_spectacular.utils import extend_schema, extend_schema_view
from apps.accounts.permissions import IsInvestigator
from apps.evidence.models import EvidenceClip, EvidenceStatus
from services.evidence import EvidenceClipService
from .models import Incident, IncidentStatus
from .serializers import (
    IncidentListSerializer,
    IncidentDetailSerializer,
    IncidentReviewActionSerializer,
)


class IncidentFilter(django_filters.FilterSet):
    min_risk = django_filters.NumberFilter(field_name='risk_score', lookup_expr='gte')
    max_risk = django_filters.NumberFilter(field_name='risk_score', lookup_expr='lte')
    min_confidence = django_filters.NumberFilter(field_name='confidence', lookup_expr='gte')
    date_from = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    date_to = django_filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')

    class Meta:
        model = Incident
        fields = [
            'video',
            'exam_hall',
            'camera',
            'incident_type',
            'severity',
            'status',
            'min_risk',
            'max_risk',
            'min_confidence',
            'date_from',
            'date_to',
        ]


@extend_schema_view(
    list=extend_schema(summary="List and filter examination incidents"),
    retrieve=extend_schema(summary="Get incident details with risk breakdown and evidence"),
)
class IncidentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing examination irregularities, reviewing evidence, and updating incident statuses.
    """
    queryset = Incident.objects.select_related(
        'video', 'exam_hall', 'camera', 'reviewed_by', 'evidence_clip'
    ).prefetch_related('related_detections').all()
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = IncidentFilter
    search_fields = ['description', 'reviewer_notes', 'exam_hall__name', 'camera__camera_code']
    ordering_fields = ['risk_score', 'start_timestamp', 'confidence', 'created_at', 'severity']

    def get_serializer_class(self):
        if self.action in ['confirm', 'dismiss', 'resolve']:
            return IncidentReviewActionSerializer
        elif self.action == 'retrieve':
            return IncidentDetailSerializer
        return IncidentListSerializer

    @extend_schema(
        summary="Confirm an examination irregularity incident",
        request=IncidentReviewActionSerializer,
    )
    @action(detail=True, methods=['post'], permission_classes=[IsInvestigator])
    def confirm(self, request, pk=None):
        incident = self.get_object()
        serializer = IncidentReviewActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        incident.status = IncidentStatus.CONFIRMED
        incident.reviewed_by = request.user
        incident.reviewed_at = timezone.now()
        if serializer.validated_data.get('notes'):
            incident.reviewer_notes = serializer.validated_data['notes']
        incident.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'reviewer_notes', 'updated_at'])

        return Response({
            '_message': 'Incident marked as CONFIRMED violation.',
            'incident': IncidentDetailSerializer(incident, context={'request': request}).data,
        })

    @extend_schema(
        summary="Dismiss incident as false positive or non-violation",
        request=IncidentReviewActionSerializer,
    )
    @action(detail=True, methods=['post'], permission_classes=[IsInvestigator])
    def dismiss(self, request, pk=None):
        incident = self.get_object()
        serializer = IncidentReviewActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        incident.status = IncidentStatus.DISMISSED
        incident.reviewed_by = request.user
        incident.reviewed_at = timezone.now()
        if serializer.validated_data.get('notes'):
            incident.reviewer_notes = serializer.validated_data['notes']
        incident.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'reviewer_notes', 'updated_at'])

        return Response({
            '_message': 'Incident marked as DISMISSED.',
            'incident': IncidentDetailSerializer(incident, context={'request': request}).data,
        })

    @extend_schema(
        summary="Resolve incident after institutional disciplinary action",
        request=IncidentReviewActionSerializer,
    )
    @action(detail=True, methods=['post'], permission_classes=[IsInvestigator])
    def resolve(self, request, pk=None):
        incident = self.get_object()
        serializer = IncidentReviewActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        incident.status = IncidentStatus.RESOLVED
        incident.reviewed_by = request.user
        incident.reviewed_at = timezone.now()
        if serializer.validated_data.get('notes'):
            incident.reviewer_notes = serializer.validated_data['notes']
        incident.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'reviewer_notes', 'updated_at'])

        return Response({
            '_message': 'Incident resolved successfully.',
            'incident': IncidentDetailSerializer(incident, context={'request': request}).data,
        })

    @extend_schema(summary="Trigger on-demand evidence video clip extraction for incident")
    @action(detail=True, methods=['post'], permission_classes=[IsInvestigator])
    def generate_evidence(self, request, pk=None):
        incident = self.get_object()
        video = incident.video

        if not video.stored_file or not os.path.exists(video.stored_file.path):
            return Response(
                {'error': 'Source video file is not available on local storage.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        clip_filename = f"evidence_{incident.id}.mp4"
        rel_clip_path = os.path.join('evidence_clips', str(incident.id), clip_filename)
        abs_clip_path = os.path.join(settings.MEDIA_ROOT, rel_clip_path)

        success, err = EvidenceClipService.generate_clip(
            source_video_path=video.stored_file.path,
            output_clip_path=abs_clip_path,
            start_seconds=incident.start_timestamp,
            end_seconds=incident.end_timestamp,
        )

        evidence_clip, _ = EvidenceClip.objects.update_or_create(
            incident=incident,
            defaults={
                'video': video,
                'start_time': max(0.0, incident.start_timestamp - 3.0),
                'end_time': incident.end_timestamp + 3.0,
                'duration': incident.duration + 6.0,
                'clip_file': rel_clip_path if success else None,
                'file_size': os.path.getsize(abs_clip_path) if (success and os.path.exists(abs_clip_path)) else 0,
                'status': EvidenceStatus.COMPLETED if success else EvidenceStatus.FAILED,
                'error_message': err or '',
            }
        )

        return Response({
            '_message': 'Evidence clip generated successfully.' if success else 'Evidence clip generation failed.',
            'evidence_clip_id': evidence_clip.id,
            'status': evidence_clip.status,
            'clip_url': request.build_absolute_uri(evidence_clip.clip_file.url) if (success and evidence_clip.clip_file) else None,
        })
