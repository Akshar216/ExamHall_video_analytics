import os
from django.http import FileResponse, Http404
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view
from .models import EvidenceClip
from .serializers import EvidenceClipSerializer


@extend_schema_view(
    list=extend_schema(summary="List all generated evidence clips"),
    retrieve=extend_schema(summary="Get evidence clip details and download URL"),
)
class EvidenceClipViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for retrieving and downloading evidentiary video clips.
    """
    queryset = EvidenceClip.objects.select_related('incident', 'video').all()
    serializer_class = EvidenceClipSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'video', 'incident']
    ordering_fields = ['created_at', 'duration', 'file_size']

    @extend_schema(summary="Download or stream raw evidence clip MP4 file")
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        clip = self.get_object()
        if not clip.clip_file or not os.path.exists(clip.clip_file.path):
            raise Http404("Evidence video file is not available on disk.")

        response = FileResponse(
            open(clip.clip_file.path, 'rb'),
            content_type='video/mp4'
        )
        response['Content-Disposition'] = f'attachment; filename="evidence_{clip.incident_id}.mp4"'
        return response
