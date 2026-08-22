import pytest
from django.urls import reverse
from rest_framework import status
from apps.accounts.models import User, UserRole


@pytest.mark.django_db
class TestAuthentication:
    def test_user_registration(self, api_client):
        url = reverse('auth-register')
        data = {
            'username': 'newproctor',
            'email': 'newproctor@test.local',
            'first_name': 'New',
            'last_name': 'Proctor',
            'password': 'ProctorPassword123!',
            'password_confirm': 'ProctorPassword123!',
            'role': UserRole.OPERATOR,
        }
        res = api_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_201_CREATED
        json_data = res.json()
        assert json_data['success'] is True
        assert User.objects.filter(email='newproctor@test.local').exists()

    def test_registration_password_mismatch(self, api_client):
        url = reverse('auth-register')
        data = {
            'username': 'mismatch',
            'email': 'mismatch@test.local',
            'password': 'Password123!',
            'password_confirm': 'Different123!',
        }
        res = api_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_400_BAD_REQUEST
        json_data = res.json()
        assert json_data['success'] is False

    def test_jwt_login(self, api_client, operator_user):
        url = reverse('auth-login')
        data = {
            'email': 'operator@test.local',
            'password': 'OperatorPassword123!',
        }
        res = api_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        assert json_data['success'] is True
        assert 'access' in json_data['data']
        assert 'refresh' in json_data['data']
        assert json_data['data']['user']['email'] == 'operator@test.local'
        assert json_data['data']['user']['role'] == UserRole.OPERATOR

    def test_current_user_profile(self, operator_client, operator_user):
        url = reverse('auth-me')
        res = operator_client.get(url)
        assert res.status_code == status.HTTP_200_OK
        json_data = res.json()
        assert json_data['data']['email'] == operator_user.email
        assert json_data['data']['role'] == UserRole.OPERATOR

    def test_change_password(self, operator_client, operator_user):
        url = reverse('auth-change-password')
        data = {
            'old_password': 'OperatorPassword123!',
            'new_password': 'NewPassword987!',
            'new_password_confirm': 'NewPassword987!',
        }
        res = operator_client.post(url, data, format='json')
        assert res.status_code == status.HTTP_200_OK
        operator_user.refresh_from_db()
        assert operator_user.check_password('NewPassword987!')
