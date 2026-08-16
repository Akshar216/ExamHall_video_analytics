import pytest
from django.urls import reverse
from rest_framework import status
from apps.reports.models import IncidentReport, ReportFormat


@pytest.mark.django_db
class TestReports:
    def test_generate_pdf_report(self, investigator_client, sample_video):
        url = reverse('reports-generate')
        data = {
            'video_id': str(sample_video.id),
            'format': 'PDF',
            'title': 'Midterm Integrity Audit Report',
            'summary': 'Test summary notes.',
        }
        res = investigator_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_201_CREATED
        json_data = res.json()
        assert json_data['success'] is True
        assert json_data['data']['report']['format'] == ReportFormat.PDF
        assert IncidentReport.objects.filter(video=sample_video).exists()

    def test_generate_json_report(self, investigator_client, sample_video):
        url = reverse('reports-generate')
        data = {
            'video_id': str(sample_video.id),
            'format': 'JSON',
            'title': 'JSON Export Report',
        }
        res = investigator_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_201_CREATED
        json_data = res.json()
        assert json_data['data']['report']['format'] == ReportFormat.JSON

    def test_download_report(self, investigator_client, sample_video):
        # Generate first
        gen_url = reverse('reports-generate')
        gen_res = investigator_client.post(gen_url, {'video_id': str(sample_video.id), 'format': 'PDF'}, format='json')
        gen_json = gen_res.json()
        report_id = gen_json['data']['report']['id']

        download_url = reverse('reports-download', kwargs={'pk': report_id})
        down_res = investigator_client.get(download_url)
        assert down_res.status_code == status.HTTP_200_OK
        assert down_res['Content-Type'] == 'application/pdf'
