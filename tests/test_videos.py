import pytest
from django.urls import reverse
from rest_framework import status
from apps.videos.models import Video, ExamHall, Camera, VideoProcessingStatus


@pytest.mark.django_db
class TestVideos:
    def test_exam_hall_crud(self, admin_client):
        # Create
        url = reverse('exam-halls-list')
        data = {
            'code': 'HALL-E201',
            'name': 'Electronic Engineering Center',
            'building': 'East Campus',
            'floor': 2,
            'capacity': 60,
        }
        res = admin_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_201_CREATED
        json_data = res.json()
        assert json_data['data']['code'] == 'HALL-E201'

    def test_camera_crud(self, admin_client, sample_exam_hall):
        url = reverse('cameras-list')
        data = {
            'exam_hall': str(sample_exam_hall.id),
            'camera_code': 'CAM-E201-01',
            'name': 'Front Aisle Cam',
            'location_description': 'Front corner',
        }
        res = admin_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_201_CREATED
        json_data = res.json()
        assert json_data['data']['camera_code'] == 'CAM-E201-01'

    def test_video_upload(self, operator_client, sample_camera, sample_exam_hall, sample_video_file):
        url = reverse('videos-list')
        data = {
            'stored_file': sample_video_file,
            'camera_id': str(sample_camera.id),
            'exam_hall_id': str(sample_exam_hall.id),
        }
        res = operator_client.post(url, data, format='multipart')
        assert res.status_code == status.HTTP_201_CREATED
        assert Video.objects.filter(original_filename='test_cctv_footage.mp4').exists()

    def test_video_detail_and_metadata(self, operator_client, sample_video):
        url = reverse('videos-detail', kwargs={'pk': sample_video.id})
        res = operator_client.get(url)
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        assert json_data['data']['original_filename'] == sample_video.original_filename

        meta_url = reverse('videos-metadata', kwargs={'pk': sample_video.id})
        meta_res = operator_client.get(meta_url)
        assert meta_res.status_code == status.HTTP_200_OK
        meta_json = meta_res.json()
        assert 'fps' in meta_json['data']

    def test_video_deletion(self, admin_client, sample_video):
        url = reverse('videos-detail', kwargs={'pk': sample_video.id})
        res = admin_client.delete(url)
        assert res.status_code == status.HTTP_204_NO_CONTENT
        assert not Video.objects.filter(id=sample_video.id).exists()
