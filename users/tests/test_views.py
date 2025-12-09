import pytest
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.authtoken.models import Token

User = get_user_model()


@pytest.mark.django_db
class TestRegistrationView:
    """Tests for user registration endpoint."""
    
    def test_register_user_successfully(self, api_client):
        """Test POST /auth/register/"""
        data = {
            'email': 'newtestuser@example.com',
            'password': 'securepass123',
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert 'token' in response.data
        assert 'user' in response.data
        assert response.data['user']['email'] == 'newtestuser@example.com'
        
        assert User.objects.filter(email='newtestuser@example.com').exists()
    
    def test_register_creates_token(self, api_client):
        data = {
            'email': 'token@example.com',
            'password': 'pass123'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        user = User.objects.get(email='token@example.com')
        assert Token.objects.filter(user=user).exists()
    
    def test_register_fails_with_duplicate_email(self, api_client, create_user):
        create_user(email='existing@example.com')
        
        data = {
            'email': 'existing@example.com',
            'password': 'pass123'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data
    
    def test_register_requires_email_field(self, api_client):
        data = {
            'password': 'pass123'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data
    
    def test_register_requires_password_field(self, api_client):
        data = {
            'email': 'test@example.com'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'password' in response.data
    
    def test_register_with_invalid_email_format(self, api_client):
        data = {
            'email': 'not-an-email',
            'password': 'pass123'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data
    
    def test_register_assigns_default_team(self, api_client):
        data = {
            'email': 'defaultteam@example.com',
            'password': 'pass123'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        user = User.objects.get(email='defaultteam@example.com')
        assert user.team.name == "Default"
    
    def test_register_password_not_in_response(self, api_client):
        data = {
            'email': 'secure@example.com',
            'password': 'secret123'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert 'password' not in response.data['user']


@pytest.mark.django_db
class TestLoginView:
    """Tests for user login endpoint."""
    
    def test_login_returns_token_for_valid_credentials(self, api_client, create_user):
        """Test POST /auth/login/"""
        create_user(email='user@example.com', password='correctpass')
        
        data = {
            'email': 'user@example.com',
            'password': 'correctpass'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'token' in response.data
        assert 'user' in response.data
        assert response.data['user']['email'] == 'user@example.com'
    
    def test_login_creates_token_if_not_exists(self, api_client, create_user):
        user = create_user(email='notoken@example.com', password='pass123')
        
        # Delete token if exists
        Token.objects.filter(user=user).delete()
        
        data = {
            'email': 'notoken@example.com',
            'password': 'pass123'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert Token.objects.filter(user=user).exists()
    
    def test_login_returns_existing_token(self, api_client, create_user):
        user = create_user(email='hastoken@example.com', password='pass123')
        existing_token = Token.objects.create(user=user)
        
        data = {
            'email': 'hastoken@example.com',
            'password': 'pass123'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['token'] == existing_token.key
    
    def test_login_fails_with_invalid_password(self, api_client, create_user):
        create_user(email='user@example.com', password='correctpass')
        
        data = {
            'email': 'user@example.com',
            'password': 'wrongpass'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'non_field_errors' in response.data
    
    def test_login_fails_with_nonexistent_user(self, api_client):
        data = {
            'email': 'nonexistent@example.com',
            'password': 'pass123'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_requires_email_and_password(self, api_client):

        response = api_client.post('/auth/login/', {'email': 'test@example.com'})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response = api_client.post('/auth/login/', {'password': 'pass123'})
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestLogoutView:
    
    def test_logout_invalidates_token(self, authenticated_client):
        """Test POST /auth/logout/ """
        user = authenticated_client.user
        token = Token.objects.get(user=user)
        
        response = authenticated_client.post('/auth/logout/')
        
        assert response.status_code == status.HTTP_200_OK
        assert not Token.objects.filter(key=token.key).exists()
    
    def test_logout_requires_authentication(self, api_client):
        response = api_client.post('/auth/logout/')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_logout_returns_success_message(self, authenticated_client):
        response = authenticated_client.post('/auth/logout/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'message' in response.data
    
    def test_logout_prevents_subsequent_api_calls(self, authenticated_client):
        token_key = Token.objects.get(user=authenticated_client.user).key
        
        # Logout
        authenticated_client.post('/auth/logout/')
        
        # Try to use token again
        authenticated_client.credentials(HTTP_AUTHORIZATION=f'Token {token_key}')
        response = authenticated_client.get('/auth/logout/')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_logout_handles_missing_token(self, authenticated_client):
        user = authenticated_client.user
        Token.objects.filter(user=user).delete()
        
        response = authenticated_client.post('/auth/logout/')
        
        # Should still return 200 (idempotent operation)
        assert response.status_code == status.HTTP_200_OK