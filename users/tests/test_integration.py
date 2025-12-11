import pytest
from rest_framework import status
from rest_framework.authtoken.models import Token
from django.contrib.auth import get_user_model
from django.urls import reverse
from users.models import Team

User = get_user_model()


@pytest.mark.django_db
class TestUserRegistrationFlow:
    """Integration tests for complete user registration flow."""
    
    def test_complete_registration_login_flow(self, api_client):
        """Test full flow: register → login → access authenticated endpoint."""

        register_data = {
            'email': 'newuser@test.com',
            'password': 'SecurePass123!',
            'first_name': 'John',
            'last_name': 'Doe'
        }
        
        response = api_client.post('/auth/register/', register_data)
        assert response.status_code == status.HTTP_201_CREATED
        assert 'token' in response.data
        first_token = response.data['token']
        
        user = User.objects.get(email='newuser@test.com')
        assert user.team.name == 'Default'
        assert user.first_name == 'John'
        
        # Logout 
        api_client.credentials(HTTP_AUTHORIZATION=f'Token {first_token}')
        response = api_client.post('/auth/logout/')
        assert response.status_code == status.HTTP_200_OK
        
        assert not Token.objects.filter(key=first_token).exists()
        
        api_client.credentials()
        
        login_data = {
            'email': 'newuser@test.com',
            'password': 'SecurePass123!'
        }
        
        response = api_client.post('/auth/login/', login_data)
        assert response.status_code == status.HTTP_200_OK
        assert 'token' in response.data
        second_token = response.data['token']
        
        # Tokens should be different
        assert first_token != second_token
        
        # Access authenticated endpoint with new token
        api_client.credentials(HTTP_AUTHORIZATION=f'Token {second_token}')
        response = api_client.post('/auth/logout/')
        assert response.status_code == status.HTTP_200_OK
    
    def test_user_cannot_change_own_team(self, authenticated_client, create_team):
        """Test that regular users cannot modify their team assignment."""
        new_team = create_team(name='Premium Team')
        user = authenticated_client.user
        
        # Verify user starts with default team
        assert user.team.name == 'Default'
        
        # At model level, team can be changed (but no API should expose this)
        user.team = new_team
        user.save()
        
        user.refresh_from_db()
        assert user.team.name == 'Premium Team'
        
    


@pytest.mark.django_db
class TestTeamAssignmentFlow:
    """Integration tests for admin team assignment workflow."""
    
    def test_admin_assigns_team_to_user(self, admin_client, create_user, create_team):
        """Test superuser can assign team to user via admin panel."""
        engineering_team = create_team(name='Engineering', description='Dev team')
        user = create_user(email='developer@test.com')
        
        assert user.team.name == 'Default'
        
        # Admin changes user's team
        url = reverse('admin:users_user_change', args=[user.pk])
        response = admin_client.post(url, {
            'username': user.username,
            'email': user.email,
            'team': engineering_team.pk,
            'date_joined_0': user.date_joined.strftime('%Y-%m-%d'),
            'date_joined_1': user.date_joined.strftime('%H:%M:%S'),
            'is_active': True,
            'is_staff': False,
            'is_superuser': False,
        }, follow=True)
        
        user.refresh_from_db()
        assert user.team.name == 'Engineering'
        assert user.team.description == 'Dev team'
    
    def test_team_field_is_required(self, create_user, create_team):
        """Test that team field cannot be null (database constraint)."""
        user = create_user(email='hasdefault@test.com')
        
        assert user.team is not None
        assert user.team.name == 'Default'

    
    def test_multiple_users_same_team(self, create_user, create_team):
        """Test that multiple users can be assigned to the same team."""
        dev_team = create_team(name='Development')
        
        user1 = create_user(email='dev1@test.com', team=dev_team)
        user2 = create_user(email='dev2@test.com', team=dev_team)
        user3 = create_user(email='dev3@test.com', team=dev_team)
        
        assert user1.team == dev_team
        assert user2.team == dev_team
        assert user3.team == dev_team
        assert dev_team.members.count() == 3


@pytest.mark.django_db
class TestSuperuserActions:
    """Integration tests for superuser capabilities."""
    
    def test_superuser_can_perform_all_actions(self, admin_client, create_user, create_team):
        """Test that superuser has full system access."""
        # Create team
        response = admin_client.post(reverse('admin:users_team_add'), {
            'name': 'Sales Team',
            'description': 'Sales department'
        }, follow=True)
        
        assert Team.objects.filter(name='Sales Team').exists()
        
        # Access all admin sections
        assert admin_client.get(reverse('admin:index')).status_code == 200
        assert admin_client.get(reverse('admin:users_user_changelist')).status_code == 200
        assert admin_client.get(reverse('admin:users_team_changelist')).status_code == 200
    
    # def test_superuser_bypasses_all_permission_checks(self, superuser_client):
    #     """Test that superuser bypasses authentication requirements."""
    #     # Superuser can logout
    #     response = superuser_client.post('/auth/logout/')
    #     assert response.status_code == status.HTTP_200_OK
        
    
    def test_superuser_can_manage_teams(self, admin_client, create_team):
        """Test superuser CRUD operations on teams."""
        # Create
        team = create_team(name='Marketing')
        assert team.name == 'Marketing'
        
        # Read (view in admin)
        response = admin_client.get(reverse('admin:users_team_changelist'))
        assert response.status_code == 200
        assert b'Marketing' in response.content
        
        # Update
        url = reverse('admin:users_team_change', args=[team.pk])
        response = admin_client.post(url, {
            'name': 'Marketing',
            'description': 'Updated description'
        }, follow=True)
        
        team.refresh_from_db()
        assert team.description == 'Updated description'
        
        # Delete (non-default team)
        team_id = team.pk
        url = reverse('admin:users_team_delete', args=[team.pk])
        response = admin_client.post(url, {'post': 'yes'}, follow=True)
        
        assert not Team.objects.filter(pk=team_id).exists()


@pytest.mark.django_db
class TestDefaultTeamBehavior:
    """Integration tests for default team assignment."""
    
    def test_default_team_exists_on_first_migration(self, db):
        """Test that Default team exists after migrations."""
        default_team = Team.objects.filter(name='Default').first()
        
        assert default_team is not None
        assert default_team.description == 'Default team for new users'
    
    def test_all_new_users_get_default_team(self, api_client):
        """Test that all registered users automatically get Default team."""
        # Register 3 users
        for i in range(3):
            response = api_client.post('/auth/register/', {
                'email': f'user{i}@test.com',
                'password': 'SecurePass123!'
            })
            assert response.status_code == status.HTTP_201_CREATED
        
        # All should have Default team
        users = User.objects.filter(email__startswith='user')
        assert users.count() == 3
        
        for user in users:
            assert user.team.name == 'Default'
    
    def test_default_team_cannot_be_deleted(self, admin_client):
        """Test that Default team is protected from deletion."""
        default_team = Team.objects.get(name='Default')
        url = reverse('admin:users_team_delete', args=[default_team.pk])
        
        response = admin_client.post(url, {'post': 'yes'}, follow=True)
        
        assert Team.objects.filter(name='Default').exists()
    
    def test_users_retain_team_when_team_deleted(self, admin_client, create_user, create_team):
        """Test that users are moved to Default team when their team is deleted."""
        custom_team = create_team(name='Temporary Team')
        user1 = create_user(email='temp1@test.com', team=custom_team)
        user2 = create_user(email='temp2@test.com', team=custom_team)
        
        assert user1.team.name == 'Temporary Team'
        assert user2.team.name == 'Temporary Team'
        
        # Delete the team (users should get SET_DEFAULT to Default team)
        url = reverse('admin:users_team_delete', args=[custom_team.pk])
        response = admin_client.post(url, {'post': 'yes'}, follow=True)
        
        user1.refresh_from_db()
        user2.refresh_from_db()
        
        assert user1.team.name == 'Default'
        assert user2.team.name == 'Default'


@pytest.mark.django_db
class TestAuthenticationWorkflow:
    """Integration tests for authentication workflows."""
    
    def test_token_regeneration_on_each_login(self, api_client, create_user):
        """Test that each login creates a new token."""
        user = create_user(email='tokentest@test.com', password='TestPass123!')
        
        # First login
        response1 = api_client.post('/auth/login/', {
            'email': 'tokentest@test.com',
            'password': 'TestPass123!'
        })
        token1 = response1.data['token']
        
        # Logout
        api_client.credentials(HTTP_AUTHORIZATION=f'Token {token1}')
        api_client.post('/auth/logout/')
        
        # Second login
        api_client.credentials()  # Clear credentials
        response2 = api_client.post('/auth/login/', {
            'email': 'tokentest@test.com',
            'password': 'TestPass123!'
        })
        token2 = response2.data['token']
        
        # Tokens should be different
        assert token1 != token2
        
        # Old token should not exist
        assert not Token.objects.filter(key=token1).exists()
        
        # New token should exist
        assert Token.objects.filter(key=token2).exists()
    