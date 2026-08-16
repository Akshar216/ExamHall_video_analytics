from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from drf_spectacular.utils import extend_schema, extend_schema_view
from apps.accounts.permissions import IsOperator, IsAdminOrReadOnly
from apps.processing.models import ProcessingJob, JobStatus
from apps.processing.serializers import ProcessingJobListSerializer
from apps.processing.tasks import trigger_processing_job
from services.video_processing.metadata import VideoMetadataService
from .models import ExamHall, Camera, Video, VideoProcessingStatus
from .serializers import (
    ExamHallSerializer,
    CameraSerializer,
    VideoListSerializer,
    VideoDetailSerializer,
    VideoUploadSerializer,
    VideoProcessTriggerSerializer,
)


@extend_schema_view(
    list=extend_schema(summary="List all examination halls"),
    retrieve=extend_schema(summary="Get exam hall details"),
    create=extend_schema(summary="Register a new exam hall"),
    update=extend_schema(summary="Update exam hall details"),
    partial_update=extend_schema(summary="Partial update exam hall details"),
    destroy=extend_schema(summary="Delete an exam hall"),
)
class ExamHallViewSet(viewsets.ModelViewSet):
    queryset = ExamHall.objects.prefetch_related('cameras', 'videos').all()
    serializer_class = ExamHallSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ['is_active', 'building', 'floor']
    search_fields = ['code', 'name', 'building']
    ordering_fields = ['code', 'name', 'capacity', 'created_at']


@extend_schema_view(
    list=extend_schema(summary="List all CCTV cameras"),
    retrieve=extend_schema(summary="Get camera details"),
    create=extend_schema(summary="Register a new CCTV camera"),
    update=extend_schema(summary="Update camera details"),
    partial_update=extend_schema(summary="Partial update camera details"),
    destroy=extend_schema(summary="Delete a camera"),
)
class CameraViewSet(viewsets.ModelViewSet):
    queryset = Camera.objects.select_related('exam_hall').all()
    serializer_class = CameraSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ['exam_hall', 'is_active', 'resolution']
    search_fields = ['camera_code', 'name', 'location_description', 'ip_address']
    ordering_fields = ['camera_code', 'created_at']


@extend_schema_view(
    list=extend_schema(summary="List all CCTV video recordings"),
    retrieve=extend_schema(summary="Get detailed video information and status"),
    create=extend_schema(summary="Upload a new CCTV video file with metadata"),
    destroy=extend_schema(summary="Delete a video recording and associated files"),
)
class VideoViewSet(viewsets.ModelViewSet):
    queryset = Video.objects.select_related('camera', 'exam_hall', 'uploaded_by').all()
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ['processing_status', 'exam_hall', 'camera', 'uploaded_by']
    search_fields = ['original_filename', 'camera__camera_code', 'exam_hall__name', 'exam_hall__code']
    ordering_fields = ['created_at', 'upload_date', 'recording_date', 'file_size', 'duration']

    def get_serializer_class(self):
        if self.action == 'create':
            return VideoUploadSerializer
        elif self.action == 'retrieve':
            return VideoDetailSerializer
        return VideoListSerializer

    def perform_create(self, serializer):
        video = serializer.save()

        # Probe video metadata offline
        if video.stored_file and hasattr(video.stored_file, 'path'):
            try:
                meta = VideoMetadataService.extract_metadata(video.stored_file.path)
                video.duration = meta.get('duration', 0.0)
                video.resolution = meta.get('resolution', '1920x1080')
                video.fps = meta.get('fps', 30.0)
                video.total_frames = meta.get('total_frames', 0)
                video.metadata.update(meta)
                video.save(update_fields=['duration', 'resolution', 'fps', 'total_frames', 'metadata'])
            except Exception:
                pass

    @extend_schema(
        summary="Trigger AI Video Intelligence Analysis Pipeline",
        description="Starts background AI processing (RF-DETR + SAM2) on the video.",
        request=VideoProcessTriggerSerializer,
        responses={202: ProcessingJobListSerializer},
    )
    @action(detail=True, methods=['post'], permission_classes=[IsOperator])
    def process(self, request, pk=None):
        video = self.get_object()

        if video.processing_status == VideoProcessingStatus.PROCESSING:
            return Response(
                {'error': 'This video is currently being processed by an active job.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = VideoProcessTriggerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        config = serializer.validated_data

        # Create processing job
        job = ProcessingJob.objects.create(
            video=video,
            requested_by=request.user,
            status=JobStatus.QUEUED,
            processing_configuration=config,
        )

        video.processing_status = VideoProcessingStatus.QUEUED
        video.save(update_fields=['processing_status', 'updated_at'])

        # Trigger background processing pipeline
        trigger_processing_job(str(job.id))

        return Response(
            {
                '_message': 'Video analysis job initiated successfully.',
                'job': ProcessingJobListSerializer(job).data,
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @extend_schema(summary="Retrieve detailed video probe metadata")
    @action(detail=True, methods=['get'])
    def metadata(self, request, pk=None):
        video = self.get_object()
        return Response({
            'video_id': video.id,
            'filename': video.original_filename,
            'duration_seconds': video.duration,
            'resolution': video.resolution,
            'fps': video.fps,
            'total_frames': video.total_frames,
            'file_size_bytes': video.file_size,
            'processing_status': video.processing_status,
            'metadata': video.metadata,
        })
