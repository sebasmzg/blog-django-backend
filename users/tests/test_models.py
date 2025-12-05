import pytest
from django.contrib.auth import get_user_model
from django.db.utils import IntegrityError
from users.models import Team 

User = get_user_model()

@pytest.mark.django_db
class TestTeamModel:
    """Tests for the Team model."""
    def test_create_team_with_all_fields(self, create_team):
        """Test creating a team with all required fields."""
        team = create_team(
            name="Engineering",
            description="Software development Team"
        )
        
        assert team.name == "Engineering"
        assert team.description == "Software development Team"
        assert team.created_at is not None
        assert team.updated_at is not None
        assert team.id is not None
        
    def test_team_str_method_returns_name(self, create_team):
        """Test the __str__ method returns team name."""
        team = create_team(
            name = "Marketing"
        )
        assert str(team) == "Marketing"
        
    def test_team_name_is_unique(self, create_team):
        """Test that team name is unique."""
        create_team(
            name="Unique team"
        )
        with pytest.raises(IntegrityError):
            create_team(
                name="Unique team"
            )
    
    def test_timestamps_auto_populate(self, create_team):
        """Test that created_at and updated_at are auto-populated."""
        team = create_team(
            name="Test Team"
        )
        assert team.created_at is not None
        assert team.updated_at is not None
        time_diff = (team.updated_at - team.created_at).total_seconds()
        assert time_diff < 1
        
@pytest.mark.django_db
class TestUserModel:
    """Tests for the custom User model."""
    
    def test_create_user_with_all_field(self, create_user):
        email = "testuser@example.com"
        user = create_user(
            email=email,
            password="testpass123"
        )
        assert user.username == email
        assert user.email == email
        assert user.check_password("testpass123")
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_superuser is False
        
    def test_create_superuser(self, create_superuser):
        """Test creating a superuser."""
        superuser = create_superuser(
            email="admin@example.com",
            password="adminpass123"
        )
        
        assert superuser.is_superuser is True
        assert superuser.is_staff is True
        assert superuser.is_active is True
        assert superuser.email == "admin@example.com"
        assert superuser.username == "admin@example.com"
        
    def test_usernamme_equals_email(self, create_user):
        """Test that username is set to email."""
        user = create_user(
            email="john@example.com",
        )
        
        assert user.email == user.email
        assert user.username == user.email
        
    def test_email_is_unique(self, create_user):
        """Test that email field is unique."""
        create_user(
            email="unique@example.com",
        )
        
        with pytest.raises(IntegrityError):
            create_user(email="unique@example.com")
            
    def test_password_is_hashed(self, create_user):
        """Test that password is stored hashed."""
        password = "securepass123"
        user = create_user(email="user@example.com", password=password)
        
        assert user.password != password
        assert user.check_password(password) is True
        
    def test_create_user_without_explicit_team(self, create_user):
        """Test that user gets a default team when no team specified."""
        user = create_user(
            email="no_team_user@example.com",
        )
        
        assert user.team is None
        
    def test_user_can_be_assigned_to_custom_team(self, create_team, create_user):
        """Test that user can be assigned to a custom team"""
        team = create_team(name="Dev Team")
        user = create_user(
            email="assigned_to_devteam@example.com",
            team=team
        )
        
        assert user.team == team
        assert user in team.members.all()
        
    def test_multiple_users_different_teams(self, create_team, create_user):
        """Test multiple users can be assigned to different teams."""
        team_a = create_team(name="Team A")
        team_b = create_team(name="Team B")
        
        user1 = create_user(email="user1@test.com", team=team_a)
        user2 = create_user(email="user2@test.com", team=team_b)
        user3 = create_user(email="user3@test.com")  # No team
        
        assert user1.team == team_a
        assert user2.team == team_b
        assert user3.team is None
        assert team_a.members.count() == 1
        assert team_b.members.count() == 1
        
    def test_user_str_method_returns_email(self, create_user):
        """Test that __str__ method returns the email."""
        user = create_user(
            email="user@example.com"
        )
        assert str(user) == "user@example.com"
        
    def test_cascade_delete_team_deletes_users(self, create_team, create_user):
        """Test that deleting a team cascades and deletes its users."""
        team = create_team(name="Temp Team")
        user1 = create_user(email="user1@example.com", team=team)
        user2 = create_user(email="user2@example.com", team=team)
        team_id = team.id
        user1_id = user1.id
        user2_id = user2.id
        
        team.delete()
        
        assert not User.objects.filter(id=user2_id).exists()
        assert not User.objects.filter(id=user1_id).exists()
        assert not team.__class__.objects.filter(id=team_id).exists()
        