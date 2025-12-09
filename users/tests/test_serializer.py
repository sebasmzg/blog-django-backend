import pytest
from django.contrib.auth import get_user_model
from users.serializers import (
    UserSerializer,
    RegistrationSerializer,
    LoginSerializer,
    TeamSerializer,
)
from users.models import Team

User = get_user_model()


@pytest.mark.django_db
class TestUserSerializer:
    """Tests for UserSerializer."""

    def test_user_serializer_excludes_password(self, create_user):
        user = create_user(email="test@example.com", password="secret123")
        serializer = UserSerializer(user)

        assert "password" not in serializer.data
        assert serializer.data["email"] == "test@example.com"

    def test_user_serializer_includes_team_data(self, create_user, create_team):
        team = create_team(name="Engineering", description="Dev team")
        user = create_user(email="dev@example.com", team=team)

        serializer = UserSerializer(user)

        assert "team" in serializer.data
        assert serializer.data["team"]["name"] == "Engineering"
        assert serializer.data["team"]["description"] == "Dev team"

    def test_user_serializer_includes_all_fields(self, create_user):
        user = create_user(email="user@test.com", first_name="John", last_name="Doe")

        serializer = UserSerializer(user)

        assert "id" in serializer.data
        assert "email" in serializer.data
        assert "first_name" in serializer.data
        assert "last_name" in serializer.data
        assert "team" in serializer.data
        assert "date_joined" in serializer.data

    def test_user_serializer_with_default_team(self, create_user):
        user = create_user(email="default@test.com")
        serializer = UserSerializer(user)

        assert serializer.data["team"]["name"] == "Default"


@pytest.mark.django_db
class TestRegistrationSerializer:
    """Tests for RegistrationSerializer."""

    def test_registration_validates_required_fields(self, db):
        serializer = RegistrationSerializer(data={})

        assert not serializer.is_valid()
        assert "email" in serializer.errors
        assert "password" in serializer.errors

    def test_registration_creates_user_with_hashed_password(self, db):
        data = {
            "email": "newuser@example.com",
            "password": "securepass123",
            "first_name": "Test",
            "last_name": "User",
        }

        serializer = RegistrationSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

        user = serializer.save()

        assert user.email == "newuser@example.com"
        assert user.password != "securepass123"
        assert user.check_password("securepass123")

    def test_registration_prevents_duplicate_emails(self, create_user):
        create_user(email="existing@example.com")

        data = {"email": "existing@example.com", "password": "pass123"}

        serializer = RegistrationSerializer(data=data)
        assert not serializer.is_valid()
        assert "email" in serializer.errors

    def test_registration_assigns_default_team(self, db):
        data = {"email": "teamtest@example.com", "password": "pass123"}

        serializer = RegistrationSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

        user = serializer.save()

        assert user.team is not None
        assert user.team.name == "Default"

    def test_registration_password_is_write_only(self, db):
        data = {"email": "writeonly@example.com", "password": "secret123"}

        serializer = RegistrationSerializer(data=data)
        assert serializer.is_valid()
        user = serializer.save()

        # Re-serialize to check output
        output_serializer = RegistrationSerializer(user)
        assert "password" not in output_serializer.data

    def test_registration_with_optional_fields(self, db):
        data = {
            "email": "optional@example.com",
            "password": "pass123",
            "first_name": "Jane",
            "last_name": "Smith",
        }

        serializer = RegistrationSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

        user = serializer.save()

        assert user.first_name == "Jane"
        assert user.last_name == "Smith"

    def test_registration_validates_email_format(self, db):
        data = {"email": "not-an-email", "password": "pass123"}

        serializer = RegistrationSerializer(data=data)
        assert not serializer.is_valid()
        assert "email" in serializer.errors

    def test_registration_requires_password(self, db):
        data = {"email": "nopass@example.com", "password": ""}

        serializer = RegistrationSerializer(data=data)
        assert not serializer.is_valid()
        assert "password" in serializer.errors


@pytest.mark.django_db
class TestLoginSerializer:
    """Tests for LoginSerializer."""

    def test_login_validates_credentials(self, create_user):
        create_user(email="login@example.com", password="correct123")

        data = {"email": "login@example.com", "password": "correct123"}

        serializer = LoginSerializer(data=data)
        assert serializer.is_valid(), serializer.errors

    def test_login_rejects_invalid_password(self, create_user):
        create_user(email="user@example.com", password="correct123")

        data = {"email": "user@example.com", "password": "wrong123"}

        serializer = LoginSerializer(data=data)
        assert not serializer.is_valid()
        assert "non_field_errors" in serializer.errors

    def test_login_rejects_nonexistent_user(self, db):
        data = {"email": "nonexistent@example.com", "password": "pass123"}

        serializer = LoginSerializer(data=data)
        assert not serializer.is_valid()
        assert "non_field_errors" in serializer.errors

    def test_login_requires_both_fields(self, db):
        # Missing password
        serializer = LoginSerializer(data={"email": "test@example.com"})
        assert not serializer.is_valid()
        assert "password" in serializer.errors

        # Missing email
        serializer = LoginSerializer(data={"password": "pass123"})
        assert not serializer.is_valid()
        assert "email" in serializer.errors

    def test_login_returns_user_on_validation(self, create_user):
        user = create_user(email="validate@example.com", password="pass123")

        data = {"email": "validate@example.com", "password": "pass123"}

        serializer = LoginSerializer(data=data)
        assert serializer.is_valid()
        assert serializer.validated_data["user"] == user


@pytest.mark.django_db
class TestTeamSerializer:
    """Tests for TeamSerializer."""

    def test_team_serializer_all_fields(self, create_team):
        team = create_team(name="Marketing", description="Marketing team")

        serializer = TeamSerializer(team)

        assert serializer.data["id"] == team.id
        assert serializer.data["name"] == "Marketing"
        assert serializer.data["description"] == "Marketing team"
        assert "created_at" in serializer.data
        assert "updated_at" in serializer.data

    def test_team_serializer_read_only_timestamps(self, db):
        data = {
            "name": "New Team",
            "description": "Test",
            "created_at": "2020-01-01T00:00:00Z",
            "updated_at": "2020-01-01T00:00:00Z",
        }

        serializer = TeamSerializer(data=data)
        assert serializer.is_valid()

        team = serializer.save()

        assert str(team.created_at.year) != "2020"

    # def test_team_serializer_includes_member_count(self, create_team, create_user):
    #     team = create_team(name="Counted Team")
    #     create_user(email="member1@test.com", team=team)
    #     create_user(email="member2@test.com", team=team)

    #     serializer = TeamSerializer(team)

    #     # This will pass if we add member_count later
    #     # For now, just check team serializes correctly
    #     assert serializer.data['name'] == "Counted Team"
