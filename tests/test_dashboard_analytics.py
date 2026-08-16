import pytest
from django.urls import reverse
from rest_framework import status
from apps.incidents.models import Incident, IncidentType, IncidentSeverity
from apps.detections.models import Detection, DetectionType
from apps.processing.models import ProcessingJob


@pytest.fixture
def populated_analytics_data(db, sample_video):
    job = ProcessingJob.objects.create(video=sample_video)
    Detection.objects.create(
        video=sample_video,
        processing_job=job,
        detection_type=DetectionType.MOBILE_PHONE,
        confidence=0.95,
        timestamp_seconds=15.0,
        bounding_box={'x': 300, 'y': 400, 'width': 50, 'height': 80},
        roi_label='Seat B4',
    )
    Incident.objects.create(
        video=sample_video,
        processing_job=job,
        exam_hall=sample_video.exam_hall,
        camera=sample_video.camera,
        incident_type=IncidentType.MOBILE_PHONE,
        severity=IncidentSeverity.CRITICAL,
        risk_score=92,
        start_timestamp=14.0,
        end_timestamp=26.0,
        duration=12.0,
        confidence=0.95,
        description="Phone usage.",
    )


@pytest.mark.django_db
class TestDashboardAndAnalytics:
    def test_dashboard_summary_endpoint(self, investigator_client, populated_analytics_data):
        url = reverse('dashboard-summary')
        res = investigator_client.get(url)
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        data = json_data['data']
        assert 'video_metrics' in data
        assert 'incident_metrics' in data
        assert data['incident_metrics']['critical_count'] >= 1
        assert len(data['recent_incidents']) >= 1

    def test_dashboard_analytics_endpoint(self, investigator_client, populated_analytics_data):
        url = reverse('dashboard-analytics')
        res = investigator_client.get(url)
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        data = json_data['data']
        assert 'exam_halls' in data
        assert 'cameras' in data

    def test_timeline_endpoint(self, investigator_client, populated_analytics_data):
        url = reverse('event-timeline')
        res = investigator_client.get(url)
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        data = json_data['data']
        assert data['total_events'] >= 1
        assert data['timeline'][0]['incident_type'] == 'MOBILE_PHONE'
        assert data['timeline'][0]['risk_score'] == 92

    def test_heatmap_endpoint(self, investigator_client, populated_analytics_data):
        url = reverse('spatial-heatmap')
        res = investigator_client.get(url)
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        data = json_data['data']
        assert 'points' in data
        assert len(data['points']) >= 1
        assert data['points'][0]['intensity'] > 0
