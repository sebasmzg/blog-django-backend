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
            'password': 'securepass12!3',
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
            'password': 'Cooorect!pass123'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        user = User.objects.get(email='token@example.com')
        assert Token.objects.filter(user=user).exists()
    
    def test_register_fails_with_duplicate_email(self, api_client, create_user):
        create_user(email='existing@example.com')
        
        data = {
            'email': 'existing@example.com',
            'password': 'ValidPass123!'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data
    
    def test_register_requires_email_field(self, api_client):
        data = {
            'password': 'ValidPass123!'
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
            'password': 'SecurePass123!'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'email' in response.data
    
    def test_register_assigns_default_team(self, api_client):
        data = {
            'email': 'defaultteam@example.com',
            'password': 'SecurePass123!'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        user = User.objects.get(email='defaultteam@example.com')
        assert user.team.name == "Default"
    
    def test_register_password_not_in_response(self, api_client):
        data = {
            'email': 'secure@example.com',
            'password': 'secret123!'
        }
        
        response = api_client.post('/auth/register/', data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert 'password' not in response.data['user']
        
    def test_register_with_optional_names(self, api_client):
        data = {
            'email': 'named@example.com',
            'password': 'CorrectPass123!',
            'first_name': 'John',
            'last_name': 'Doe'
        }

        response = api_client.post('/auth/register/', data)

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['user']['first_name'] == 'John'
        assert response.data['user']['last_name'] == 'Doe'
        
    def test_register_fails_with_weak_password(self, api_client):
        response = api_client.post('/auth/register/', {
            'email': 'weak@example.com',
            'password': '123456'
        })

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'password' in response.data


@pytest.mark.django_db
class TestLoginView:
    """Tests for user login endpoint."""
    
    def test_login_returns_token_for_valid_credentials(self, api_client, create_user):
        """Test POST /auth/login/"""
        create_user(email='user@example.com', password='correctpass5432#')
        
        data = {
            'email': 'user@example.com',
            'password': 'correctpass5432#'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'token' in response.data
        assert 'user' in response.data
        assert response.data['user']['email'] == 'user@example.com'
    
    def test_login_creates_token_if_not_exists(self, api_client, create_user):
        user = create_user(email='notoken@example.com', password='PassCredential123!')
        
        # Delete token if exists
        Token.objects.filter(user=user).delete()
        
        data = {
            'email': 'notoken@example.com',
            'password': 'PassCredential123!'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert Token.objects.filter(user=user).exists()
    
    def test_login_returns_existing_token(self, api_client, create_user):
        user = create_user(email='hastoken@example.com', password='ValidPass123!')
        existing_token = Token.objects.create(user=user)
        
        data = {
            'email': 'hastoken@example.com',
            'password': 'ValidPass123!'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['token'] == existing_token.key
    
    def test_login_fails_with_invalid_password(self, api_client, create_user):
        create_user(email='user@example.com', password='CorrectPass123!')
        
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
            'password': 'CorrectPass123!'
        }
        
        response = api_client.post('/auth/login/', data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_requires_email_and_password(self, api_client):

        response = api_client.post('/auth/login/', {'email': 'test@example.com'})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        response = api_client.post('/auth/login/', {'password': 'Cooorect!pass123'})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
    def test_login_is_case_insensitive(self, api_client, create_user):
        create_user(email='case@example.com', password='Cooorect!pass123')

        response = api_client.post('/auth/login/', {
            'email': 'CaSe@Example.Com',
            'password': 'Cooorect!pass123'
        })

        assert response.status_code == status.HTTP_200_OK
        
    def test_login_returns_team_structure(self, api_client, create_user):
        user = create_user(email='team@example.com', password='Cooorect!pass123')

        response = api_client.post('/auth/login/', {
            'email': 'team@example.com',
            'password': 'Cooorect!pass123'
        })

        assert 'team' in response.data['user']
        assert 'name' in response.data['user']['team']




@pytest.mark.django_db
class TestLogoutView:
    
    def test_logout_invalidates_token(self, authenticated_client):
        """Test POST /auth/logout/ """
        user = authenticated_client.user
        token = authenticated_client.token
        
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
        token_key = authenticated_client.token.key
        
        # Logout
        authenticated_client.post('/auth/logout/')
        
        # Try to use token again
        from rest_framework.test import APIClient
        new_client = APIClient()
        new_client.credentials(HTTP_AUTHORIZATION=f'Token {token_key}')
        response = new_client.post('/auth/logout/')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_logout_handles_missing_token(self, authenticated_client):
        user = authenticated_client.user
        Token.objects.filter(user=user).delete()
        
        response = authenticated_client.post('/auth/logout/')
        
        # Should still return 200 (idempotent operation)
        assert response.status_code == status.HTTP_200_OK
        
    def test_logout_user_without_token_attribute(self, authenticated_client):
        authenticated_client.user.auth_token = None

        response = authenticated_client.post('/auth/logout/')

        assert response.status_code == status.HTTP_200_OK
        
    def test_logout_disallows_get_method(self, authenticated_client):
        response = authenticated_client.get('/auth/logout/')
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

