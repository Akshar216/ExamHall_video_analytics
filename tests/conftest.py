import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User, UserRole
from apps.videos.models import ExamHall, Camera, Video, VideoProcessingStatus


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user(db):
    user = User.objects.create_user(
        username='testadmin',
        email='admin@test.local',
        password='AdminPassword123!',
        role=UserRole.ADMIN,
        first_name='Admin',
        last_name='User',
        is_staff=True,
        is_superuser=True,
    )
    return user


@pytest.fixture
def investigator_user(db):
    user = User.objects.create_user(
        username='testinvestigator',
        email='investigator@test.local',
        password='InvestigatorPassword123!',
        role=UserRole.INVESTIGATOR,
        first_name='Investigator',
        last_name='User',
    )
    return user


@pytest.fixture
def operator_user(db):
    user = User.objects.create_user(
        username='testoperator',
        email='operator@test.local',
        password='OperatorPassword123!',
        role=UserRole.OPERATOR,
        first_name='Operator',
        last_name='User',
    )
    return user


@pytest.fixture
def admin_client(api_client, admin_user):
    refresh = RefreshToken.for_user(admin_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def investigator_client(api_client, investigator_user):
    refresh = RefreshToken.for_user(investigator_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def operator_client(api_client, operator_user):
    refresh = RefreshToken.for_user(operator_user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client


@pytest.fixture
def sample_exam_hall(db):
    return ExamHall.objects.create(
        code='HALL-T101',
        name='Test Examination Auditorium',
        building='Building T',
        floor=1,
        capacity=100,
    )


@pytest.fixture
def sample_camera(db, sample_exam_hall):
    return Camera.objects.create(
        exam_hall=sample_exam_hall,
        camera_code='CAM-TEST-01',
        name='Test Angle 1',
        location_description='Front view',
    )


@pytest.fixture
def sample_video_file():
    dummy_bytes = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00isommp42\x00\x00\x00\x08free" + (b"\x00" * 1024 * 10)
    return SimpleUploadedFile(
        name="test_cctv_footage.mp4",
        content=dummy_bytes,
        content_type="video/mp4",
    )


@pytest.fixture
def sample_video(db, sample_exam_hall, sample_camera, operator_user, sample_video_file):
    video = Video.objects.create(
        original_filename='test_cctv_footage.mp4',
        stored_file=sample_video_file,
        file_size=len(sample_video_file),
        file_type='video/mp4',
        duration=120.0,
        resolution='1920x1080',
        fps=30.0,
        total_frames=3600,
        camera=sample_camera,
        exam_hall=sample_exam_hall,
        uploaded_by=operator_user,
        processing_status=VideoProcessingStatus.UPLOADED,
    )
    return video
