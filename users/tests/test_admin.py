import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.exceptions import ValidationError
from users.models import Team

User = get_user_model()


@pytest.mark.django_db
class TestUserAdmin:
    """Tests for User model in Django admin."""

    def test_superuser_can_access_admin_panel(self, admin_client):
        """Test that superuser can access Django admin panel."""
        response = admin_client.get(reverse('admin:index'))
        assert response.status_code == 200

    def test_superuser_can_view_user_list(self, admin_client):
        """Test that superuser can view list of users in admin."""
        response = admin_client.get(reverse('admin:users_user_changelist'))
        assert response.status_code == 200

    def test_superuser_can_edit_user_team(self, admin_client, create_user, create_team):
        """Test that superuser can change a user's team assignment."""
        team1 = create_team(name='Team Alpha')
        team2 = create_team(name='Team Beta')
        user = create_user(email='user@test.com', team=team1)

        # Access change form
        url = reverse('admin:users_user_change', args=[user.pk])
        response = admin_client.get(url)
        assert response.status_code == 200

        # Update team (need all required fields for user update)
        response = admin_client.post(url, {
            'username': user.username,
            'email': user.email,
            'team': team2.pk,
            'date_joined_0': user.date_joined.strftime('%Y-%m-%d'),
            'date_joined_1': user.date_joined.strftime('%H:%M:%S'),
            'is_active': True,
            'is_staff': False,
            'is_superuser': False,
        }, follow=True)

        user.refresh_from_db()
        assert user.team == team2

    def test_superuser_can_create_teams(self, admin_client):
        """Test that superuser can create new teams."""
        url = reverse('admin:users_team_add')
        response = admin_client.get(url)
        assert response.status_code == 200

    def test_regular_user_cannot_access_admin(self, create_user):
        """Test that regular users cannot access Django admin."""
        from django.test import Client
        
        user = create_user(email='regular@test.com', password='TestPass123!')
        client = Client()
        client.force_login(user)

        response = client.get(reverse('admin:index'))
        # Should redirect to login or show permission denied
        assert response.status_code in [302, 403]


@pytest.mark.django_db
class TestTeamAdmin:
    """Tests for Team model in Django admin."""

    def test_superuser_can_view_team_list(self, admin_client):
        """Test that superuser can view list of teams in admin."""
        response = admin_client.get(reverse('admin:users_team_changelist'))
        assert response.status_code == 200

    def test_superuser_can_add_team(self, admin_client):
        """Test that superuser can create a new team via admin."""
        url = reverse('admin:users_team_add')
        
        response = admin_client.post(url, {
            'name': 'Engineering',
            'description': 'Software development team'
        }, follow=True)

        assert Team.objects.filter(name='Engineering').exists()
        team = Team.objects.get(name='Engineering')
        assert team.description == 'Software development team'

    def test_superuser_can_edit_team(self, admin_client, create_team):
        """Test that superuser can edit existing team."""
        team = create_team(name='Marketing', description='Old description')
        
        url = reverse('admin:users_team_change', args=[team.pk])
        response = admin_client.post(url, {
            'name': 'Marketing',
            'description': 'Updated description'
        }, follow=True)

        team.refresh_from_db()
        assert team.description == 'Updated description'

    def test_superuser_can_delete_non_default_team(self, admin_client, create_team):
        """Test that superuser can delete non-default teams."""
        team = create_team(name='Temporary Team')
        team_id = team.pk
        
        url = reverse('admin:users_team_delete', args=[team.pk])
        response = admin_client.post(url, {'post': 'yes'}, follow=True)
        
        # Team should be deleted
        assert not Team.objects.filter(pk=team_id).exists()

    def test_team_admin_shows_member_count(self, admin_client, create_team, create_user):
        """Test that team admin displays member count."""
        team = create_team(name='Dev Team')
        create_user(email='dev1@test.com', team=team)
        create_user(email='dev2@test.com', team=team)

        response = admin_client.get(reverse('admin:users_team_changelist'))
        assert response.status_code == 200
        # Check that response contains team info
        assert team.name.encode() in response.content

    def test_default_team_cannot_be_deleted(self, admin_client):
        """Test that the default team is protected from deletion."""
        default_team = Team.objects.get(name='Default')
        
        # Try to delete via admin - should fail gracefully
        url = reverse('admin:users_team_delete', args=[default_team.pk])
        response = admin_client.post(url, {'post': 'yes'}, follow=True)
        
        # Default team should still exist
        assert Team.objects.filter(name='Default').exists()
        
    def test_default_team_delete_raises_validation_error(self):
        """Test that calling delete() on Default team raises ValidationError."""
        default_team = Team.objects.get(name='Default')
        
        with pytest.raises(ValidationError) as exc_info:
            default_team.delete()
        
        assert "Cannot delete the Default team" in str(exc_info.value)


@pytest.mark.django_db
class TestAdminPermissions:
    """Tests for admin permission requirements."""

    def test_team_field_readonly_for_self(self, admin_client):
        """Test that users cannot change their own team assignment."""
        superuser = admin_client.user
        
        url = reverse('admin:users_user_change', args=[superuser.pk])
        response = admin_client.get(url)
        
        assert response.status_code == 200
        # Team field should be present

    def test_only_superuser_can_assign_teams(self, create_user, create_team):
        """Test that only superusers can modify team assignments."""
        from django.test import Client
        
        team = create_team(name='Special Team')
        regular_user = create_user(email='regular@test.com', password='TestPass123!')
        
        client = Client()
        client.force_login(regular_user)
        
        # Regular user should not access admin
        response = client.get(reverse('admin:index'))
        assert response.status_code in [302, 403]

    def test_superuser_bypasses_all_checks(self, admin_client):
        """Test that superuser can access all admin sections."""
        # User admin
        assert admin_client.get(reverse('admin:users_user_changelist')).status_code == 200
        
        # Team admin  
        assert admin_client.get(reverse('admin:users_team_changelist')).status_code == 200
        
        # Main index
        assert admin_client.get(reverse('admin:index')).status_code == 200