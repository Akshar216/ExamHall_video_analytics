import pytest
from django.urls import reverse
from rest_framework import status
from apps.incidents.models import Incident, IncidentStatus, IncidentSeverity, IncidentType
from apps.processing.models import ProcessingJob, JobStatus


@pytest.fixture
def sample_incident(db, sample_video):
    job = ProcessingJob.objects.create(
        video=sample_video,
        status=JobStatus.COMPLETED,
    )
    incident = Incident.objects.create(
        video=sample_video,
        processing_job=job,
        exam_hall=sample_video.exam_hall,
        camera=sample_video.camera,
        incident_type=IncidentType.MOBILE_PHONE,
        severity=IncidentSeverity.CRITICAL,
        risk_score=92,
        start_timestamp=15.0,
        end_timestamp=28.0,
        duration=13.0,
        confidence=0.95,
        description="Candidate at Seat B4 using phone.",
        status=IncidentStatus.NEW,
    )
    return incident


@pytest.mark.django_db
class TestIncidents:
    def test_incident_list_and_filtering(self, investigator_client, sample_incident):
        url = reverse('incidents-list')
        res = investigator_client.get(url)
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        assert len(json_data['data']['results']) >= 1

        # Filter by severity
        filter_res = investigator_client.get(f"{url}?severity=CRITICAL")
        assert filter_res.status_code == status.HTTP_200_OK
        filter_json = filter_res.json()
        assert len(filter_json['data']['results']) >= 1

        empty_res = investigator_client.get(f"{url}?severity=LOW")
        assert empty_res.status_code == status.HTTP_200_OK
        empty_json = empty_res.json()
        assert len(empty_json['data']['results']) == 0

    def test_incident_confirm_action(self, investigator_client, sample_incident):
        url = reverse('incidents-confirm', kwargs={'pk': sample_incident.id})
        data = {'notes': 'Verified on footage, student confirmed smartphone usage.'}
        res = investigator_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_200_OK
        sample_incident.refresh_from_db()
        assert sample_incident.status == IncidentStatus.CONFIRMED
        assert sample_incident.reviewer_notes == data['notes']
        assert sample_incident.reviewed_by is not None

    def test_incident_dismiss_action(self, investigator_client, sample_incident):
        url = reverse('incidents-dismiss', kwargs={'pk': sample_incident.id})
        data = {'notes': 'Dismissed: Object was an approved scientific calculator.'}
        res = investigator_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_200_OK
        sample_incident.refresh_from_db()
        assert sample_incident.status == IncidentStatus.DISMISSED

    def test_incident_generate_evidence(self, investigator_client, sample_incident):
        url = reverse('incidents-generate-evidence', kwargs={'pk': sample_incident.id})
        res = investigator_client.post(url)
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        assert json_data['data']['status'] in ['COMPLETED', 'QUEUED']
        assert hasattr(sample_incident, 'evidence_clip')
