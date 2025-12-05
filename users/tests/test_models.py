import time
from django.forms import ValidationError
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
        
    def test_cannot_create_team_without_name(self, db):
        """Test that team name is required."""
        with pytest.raises(ValidationError):
            team = Team(description="No name team")
            team.full_clean()
        
    def test_team_name_cannot_be_only_spaces(create_team, db):
        """Test that team name cannorr be only spaces."""
        with pytest.raises(ValidationError):
            team = Team(
                name="   ",
                description="only spaces team"
            )
            team.full_clean()
    
    def test_team_description_default(self, db):
        """Test thart description defaults to empty string."""
        team = Team.objects.create(name="No Description Team")
        assert team.description == ""
    
    def test_team_ordering_alphabetical(self, create_team):
        """Test that teams are ordered alphabetically by name."""
        team_c = create_team(name="Charlie")
        team_a = create_team(name="Alpha")
        team_b = create_team(name="Bravo")
        teams = list(Team.objects.all())
        assert teams[0] == team_a
        assert teams[1] == team_b
        assert teams[2] == team_c
        
    def test_team_description_allows_large_text(self, create_team):
        """Test that team description can hold large text."""
        large_text = "A" * 5000  
        team = create_team(
            name="Large Description Team",
            description=large_text
        )
        assert team.description == large_text
        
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
            
    def test_default_team_exists_only_once(self, db):
        """Test that the default team cannot be duplicated."""
        default_teams = Team.objects.filter(name="Default")
        assert default_teams.count() == 1
        
        with pytest.raises(IntegrityError):
            Team.objects.create(name="Default", description="Another default team")
            
    def test_timestamps_auto_populate(self, create_team):
        """Test that created_at and updated_at are auto-populated."""
        team = create_team(
            name="Test Team"
        )
        assert team.created_at is not None
        assert team.updated_at is not None
        time_diff = (team.updated_at - team.created_at).total_seconds()
        assert time_diff < 1
        
    def test_team_unique_constraint_case_insensitive(self, create_team):
        """Test that names are case sensitive django default."""
        create_team(name="CaseSensitive")
        team2 = create_team(name="casesensitive")
        assert team2.name == "casesensitive"
        
    def test_team_updated_at_changes(self, create_team):
        team = create_team(name="Updated Test")
        original_updated_at = team.updated_at
        time.sleep(0.1)
        team.description = "Updated description"
        team.save()
        assert team.updated_at > original_updated_at
    
    def test_team_update_does_not_change_created_at(self, create_team):
        team = create_team(name="Create test")
        original_created_at = team.created_at
        time.sleep(0.1)
        team.name = "Updated Name"
        team.save()
        assert team.created_at == original_created_at
    
    def test_delete_team_sets_users_to_default(self, create_team, create_user):
        """Test that deleting a team sets users' team to default."""
        team = create_team(name="Temp Team")
        user1 = create_user(email="user1@example.com", team=team)
        user2 = create_user(email="user2@example.com", team=team)
        user1_id = user1.id
        user2_id = user2.id
        
        team.delete()
        
        assert User.objects.filter(id=user1_id).exists()
        assert User.objects.filter(id=user2_id).exists()
        
        user1.refresh_from_db()
        user2.refresh_from_db()
        
        assert user1.team.name == "Default"
        assert user2.team.name == "Default"
        
    def test_team_name_max_length(self, db):
        """Test that team name respects max_length constraint."""
        long_name = "A" * 101  # 101 characters (limit is 100)
        with pytest.raises(ValidationError):
            team = Team(name=long_name)
            team.full_clean()
    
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
        
    def test_superuser_must_have_is_staff_true(self, create_superuser):
        with pytest.raises(ValueError, match="Superuser must have is_staff=True"):
            create_superuser(
                email="admin@test.com",
                password="pass123",
                is_staff=False
            )
    
    def test_superuser_must_have_is_superuser_true(self, create_superuser):
        with pytest.raises(ValueError, match="Superuser must have is_superuser=True"):
            create_superuser(
                email="admin@test.com",
                password="pass123",
                is_superuser=False
            )
        
    def test_usernamme_equals_email(self, create_user):
        """Test that username is set to email."""
        user = create_user(
            email="john@example.com",
        )
        
        assert user.username == user.email
        
    def test_email_is_unique(self, create_user):
        create_user(email="unique@example.com")
        
        with pytest.raises(IntegrityError):
            User.objects.create(
                username="unique@example.com",
                email="unique@example.com",
                password="pass123"
            )
            
    def test_create_user_with_whitespace_email_raises(create_user):
        with pytest.raises(ValidationError):
            user = User(username="   ", email="   ", password="pass123")
            user.full_clean()
            
    def test_create_user_with_invalid_email_format_raises(db):
        with pytest.raises(ValidationError):
            user = User(username="notanemail", email="notanemail")
            user.full_clean()
    
    def test_user_save_without_email_fails(db):
        with pytest.raises(ValidationError):
            user = User(username="", email="")
            user.full_clean()
    
    def test_user_cannot_have_null_email(self, db):
        with pytest.raises((IntegrityError, ValueError)):
            User.objects.create(username=None, email=None)
    
    def test_user_team_not_null(self, create_user):
        user = create_user(email="test@test.com")
        assert user.team is not None    
        
    def test_cannot_create_user_without_password(self, db):
        user = User.objects.create_user(username="nopass@test.com", email="nopass@test.com")
        assert not user.has_usable_password()
      
    def test_password_is_hashed(self, create_user):
        """Test that password is stored hashed."""
        password = "securepass123"
        user = create_user(email="user@example.com", password=password)
        
        assert user.password != password
        assert user.check_password(password) is True
        
    def test_password_minimal_length(self, create_user):
        user = create_user(
            email="short@test.com",
            password="123"  # min por defecto es 8 en Django
        )
        assert user.check_password("123")
    
    def test_reassign_user_to_same_team(self, create_user, create_team):
        team = create_team(name="Same Team")
        user = create_user(email="user@test.com", team=team)
        
        user.team = team
        user.save()
        
        user.refresh_from_db()
        assert user.team == team
        
    def test_create_user_get_default_team(self, create_user):
        """Test that user gets a default team when no team specified."""
        user = create_user(
            email="no_team_user@example.com",
        )
        
        assert user.team is not None
        assert user.team.name == "Default"
        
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
        assert user3.team.name == "Default"
        assert team_a.members.count() == 1
        
    def test_switching_many_users_to_same_team(self, create_team, create_user):
        team_old = create_team(name="Old Team")
        team_new = create_team(name="New Team")
        
        user1 = create_user(email="user1@test.com", team=team_old)
        user2 = create_user(email="user2@test.com", team=team_old)
        user3 = create_user(email="user3@test.com", team=team_old)
        
        for user in [user1, user2, user3]:
            user.team = team_new
            user.save()
        
        assert team_new.members.count() == 3
        assert team_old.members.count() == 0
        
    def test_user_reassigned_multiple_times(self, create_team, create_user):
        team1 = create_team(name="Team 1")
        team2 = create_team(name="Team 2")
        team3 = create_team(name="Team 3")
        
        user = create_user(email="nomad@test.com", team=team1)
        assert user.team == team1
        
        user.team = team2
        user.save()
        user.refresh_from_db()
        assert user.team == team2
        
        user.team = team3
        user.save()
        user.refresh_from_db()
        assert user.team == team3
        
    def test_user_str_method_returns_email(self, create_user):
        """Test that __str__ method returns the email."""
        user = create_user(
            email="user@example.com"
        )
        assert str(user) == "user@example.com"
        
    def test_user_ordering_by_date_joined(self, create_user):
        user1 = create_user(email="first@test.com")
        time.sleep(0.1)
        user2 = create_user(email="second@test.com")
        time.sleep(0.1)
        user3 = create_user(email="third@test.com")
        
        users = list(User.objects.all())
        # Ordering is ['-date_joined'], so newest first
        assert users[0].email == "third@test.com"
        assert users[1].email == "second@test.com"
        assert users[2].email == "first@test.com"
        
    def test_delete_user_does_not_delete_team(self, create_team, create_user):
        team = create_team(name="Persistent Team")
        team_id = team.id
        
        user = create_user(email="temp@test.com", team=team)
        user.delete()
        
        assert Team.objects.filter(id=team_id).exists()
        
    def test_team_members_reverse_relation(self, create_team, create_user):
        team = create_team(name="Reverse Test")
        
        user1 = create_user(email="member1@test.com", team=team)
        user2 = create_user(email="member2@test.com", team=team)
        user3 = create_user(email="member3@test.com", team=team)
        
        # Access via reverse relation 'members'
        members = team.members.all()
        assert members.count() == 3
        assert user1 in members
        assert user2 in members
        assert user3 in members
        
    def test_username_auto_updates_on_email_change(self, create_user):
        user = create_user(email="old@test.com")
        assert user.username == "old@test.com"
        
        user.email = "new@test.com"
        user.save()
        
        user.refresh_from_db()
        assert user.username == "new@test.com"
        assert user.email == "new@test.com"
    
    def test_team_change_persists(self, create_team, create_user):
        team1 = create_team(name="Initial Team")
        team2 = create_team(name="Final Team")
        
        user = create_user(email="change@test.com", team=team1)
        user_id = user.id
        
        user.team = team2
        user.save()
        
        user_from_db = User.objects.get(id=user_id)
        assert user_from_db.team == team2    
    
    def test_reassign_user_to_default_team(self, create_team, create_user):
        custom_team = create_team(name="Custom Team")
        user = create_user(email="back@test.com", team=custom_team)
        
        # Reassign to Default
        default_team = Team.objects.get(name="Default")
        user.team = default_team
        user.save()
        
        user.refresh_from_db()
        assert user.team.name == "Default"
    
    def test_required_fields_empty(self, db):
        """Test that REQUIRED_FIELDS is empty (only email needed)."""
        assert User.REQUIRED_FIELDS == []
    
    def test_user_email_case_sensitivity(self, create_user):
        """Test that emails are case-sensitive in database."""
        user1 = create_user(email="Test@Example.com")
        user2 = create_user(email="test@example.com")
        
        assert user1.email != user2.email
        
    def test_multiple_users_same_default_team(self, create_user):
        """Test that multiple users can share Default team."""
        user1 = create_user(email="user1@test.com")
        user2 = create_user(email="user2@test.com")
        user3 = create_user(email="user3@test.com")
        
        default_team = Team.objects.get(name="Default")
        
        assert user1.team == default_team
        assert user2.team == default_team
        assert user3.team == default_team
        assert default_team.members.count() >= 3