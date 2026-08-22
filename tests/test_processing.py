import pytest
from django.urls import reverse
from rest_framework import status
from apps.videos.models import VideoProcessingStatus
from apps.processing.models import ProcessingJob, JobStatus
from apps.processing.tasks import execute_video_processing_pipeline


@pytest.mark.django_db
class TestProcessingPipeline:
    def test_trigger_processing_endpoint(self, operator_client, sample_video):
        url = reverse('videos-process', kwargs={'pk': sample_video.id})
        data = {
            'detection_types': ['PERSON', 'MOBILE_PHONE', 'UNAUTHORIZED_OBJECT'],
            'confidence_threshold': 0.65,
            'risk_sensitivity': 'STANDARD',
        }
        res = operator_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_202_ACCEPTED
        json_data = res.json()
        assert json_data['success'] is True
        assert ProcessingJob.objects.filter(video=sample_video).exists()

    def test_pipeline_execution_success(self, sample_video):
        job = ProcessingJob.objects.create(
            video=sample_video,
            status=JobStatus.QUEUED,
            processing_configuration={
                'confidence_threshold': 0.60,
                'detection_types': ['PERSON', 'MOBILE_PHONE', 'UNAUTHORIZED_OBJECT'],
            }
        )

        execute_video_processing_pipeline(str(job.id))
        job.refresh_from_db()
        sample_video.refresh_from_db()

        assert job.status == JobStatus.COMPLETED
        assert job.progress_percentage == 100
        assert sample_video.processing_status == VideoProcessingStatus.COMPLETED
        assert job.detections.count() > 0
        assert job.incidents.count() > 0

    def test_job_cancel_and_retry(self, operator_client, sample_video):
        job = ProcessingJob.objects.create(
            video=sample_video,
            status=JobStatus.PROCESSING,
        )

        # Cancel
        cancel_url = reverse('processing-jobs-cancel', kwargs={'pk': job.id})
        cancel_res = operator_client.post(cancel_url)
        assert cancel_res.status_code == status.HTTP_200_OK
        job.refresh_from_db()
        assert job.status == JobStatus.CANCELLED

        # Retry
        retry_url = reverse('processing-jobs-retry', kwargs={'pk': job.id})
        retry_res = operator_client.post(retry_url)
        assert retry_res.status_code == status.HTTP_200_OK
        job.refresh_from_db()
        assert job.status in [JobStatus.QUEUED, JobStatus.PROCESSING, JobStatus.COMPLETED]
