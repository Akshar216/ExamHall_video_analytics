from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter
from apps.accounts.permissions import IsOperator
from apps.videos.models import VideoProcessingStatus
from .models import ProcessingJob, JobStatus
from .serializers import ProcessingJobListSerializer, ProcessingJobDetailSerializer
from .tasks import trigger_processing_job


@extend_schema_view(
    list=extend_schema(summary="List all AI video processing jobs"),
    retrieve=extend_schema(summary="Get processing job status, telemetry and progress"),
)
class ProcessingJobViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for monitoring and controlling AI video processing pipeline jobs.
    """
    queryset = ProcessingJob.objects.select_related('video', 'requested_by').all()
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status', 'video', 'requested_by']
    search_fields = ['video__original_filename', 'ai_engine_version']
    ordering_fields = ['created_at', 'start_time', 'progress_percentage']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProcessingJobDetailSerializer
        return ProcessingJobListSerializer

    @extend_schema(summary="Cancel an active or queued processing job")
    @action(detail=True, methods=['post'], permission_classes=[IsOperator])
    def cancel(self, request, pk=None):
        job = self.get_object()
        if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
            return Response(
                {'error': f"Cannot cancel job in state '{job.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        job.status = JobStatus.CANCELLED
        job.append_log(f"Job manually cancelled by user {request.user.username}.", "WARNING")
        job.save(update_fields=['status', 'logs', 'updated_at'])

        video = job.video
        video.processing_status = VideoProcessingStatus.CANCELLED
        video.save(update_fields=['processing_status', 'updated_at'])

        return Response({
            '_message': 'Processing job cancelled successfully.',
            'job': ProcessingJobListSerializer(job).data,
        })

    @extend_schema(summary="Retry a failed or cancelled processing job")
    @action(detail=True, methods=['post'], permission_classes=[IsOperator])
    def retry(self, request, pk=None):
        job = self.get_object()
        if job.status not in [JobStatus.FAILED, JobStatus.CANCELLED]:
            return Response(
                {'error': f"Only failed or cancelled jobs can be retried. Current status is '{job.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        job.status = JobStatus.QUEUED
        job.progress_percentage = 0
        job.error_message = ''
        job.append_log("Job queued for retry.", "INFO")
        job.save(update_fields=['status', 'progress_percentage', 'error_message', 'logs', 'updated_at'])

        video = job.video
        video.processing_status = VideoProcessingStatus.QUEUED
        video.save(update_fields=['processing_status', 'updated_at'])

        trigger_processing_job(str(job.id))

        return Response({
            '_message': 'Processing job re-queued successfully.',
            'job': ProcessingJobListSerializer(job).data,
        })

    @extend_schema(summary="Retrieve execution and debug logs for a job")
    @action(detail=True, methods=['get'])
    def logs(self, request, pk=None):
        job = self.get_object()
        return Response({
            'job_id': job.id,
            'status': job.status,
            'progress_percentage': job.progress_percentage,
            'logs': job.logs or [],
        })
