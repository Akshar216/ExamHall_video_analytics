import pytest
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from apps.datasets.models import Dataset, DatasetType, AnnotationFormat


@pytest.mark.django_db
class TestDatasets:
    def test_dataset_upload_and_management(self, admin_client):
        url = reverse('datasets-list')
        dummy_file = SimpleUploadedFile("annotations.json", b'{"categories": []}', content_type="application/json")
        data = {
            'name': 'Exam Mobile Phone Benchmark',
            'code': 'DS-BENCH-01',
            'description': 'Annotated frames for training.',
            'version': 'v1.0.0',
            'dataset_type': DatasetType.TRAINING,
            'annotation_format': AnnotationFormat.COCO,
            'sample_count': 500,
            'file': dummy_file,
        }
        res = admin_client.post(url, data, format='multipart')
        assert res.status_code == status.HTTP_201_CREATED
        assert Dataset.objects.filter(code='DS-BENCH-01').exists()

    def test_dataset_download(self, admin_client):
        dataset = Dataset.objects.create(
            name='Test DS',
            code='DS-DOWN-01',
            file=SimpleUploadedFile("data.zip", b"dummy zip content"),
            created_by=admin_client.handler._force_user if hasattr(admin_client, 'handler') else None,
        )
        url = reverse('datasets-download', kwargs={'pk': dataset.id})
        res = admin_client.get(url)
        assert res.status_code == status.HTTP_200_OK
