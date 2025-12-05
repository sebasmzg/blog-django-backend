import pytest
from faker import Faker
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

fake = Faker()
User = get_user_model()


@pytest.fixture
def api_client():
    """Return a DRF API client for tests."""
    return APIClient()


@pytest.fixture
def create_user(db):
    """Factory fixture to create users."""
    def make_user(email=None, password="testpass123",team=None, **kwargs):
        if not email:
            email = fake.email()
            
        if team is None:
            from users.models import Team
            team,_ = Team.objects.get_or_create(
                name='Default', defaults={'description': 'Default team for new users'}
            )

        return User.objects.create_user(
            username=email,
            email=email,
            password=password,
            team= team,
            **kwargs
        )
    return make_user

@pytest.fixture
def create_superuser(db):
    """Factory fixture for creating superusers."""
    def make_superuser(email=None, password="adminpass123",team=None, **kwargs):
        if not email:
            email = "admin@example.com"
            
        if team is None:
            from users.models import Team
            team, _ = Team.objects.get_or_create(
                name='Default',
                defaults={'description': 'Default team for new users'}
            )

        return User.objects.create_superuser(
            username=email,
            email=email,
            password=password,
            team=team,
            **kwargs
        )
    return make_superuser

@pytest.fixture
def authenticated_client(api_client, create_user):
    """Provide an authenticated API client."""
    user = create_user(email=fake.email())
    api_client.force_authenticate(user=user)
    api_client.user = user  
    return api_client



@pytest.fixture
def superuser_client(api_client, create_superuser):
    """Provide a superuser authenticated API client. with superuser"""
    superuser = create_superuser(email='admin@example.com')
    api_client.force_authenticate(user=superuser)
    api_client.user = superuser
    return api_client

@pytest.fixture
def create_team(db):
    """Factory fixture for creating teams."""
    from users.models import Team
    
    def make_team(name=None, description=""):
        if not name:
            import uuid
            name = f"Team {uuid.uuid4().hex[:8]}" #example name: Team a1b2c3d4
        
        return Team.objects.create(
            name=name,
            description=description
        )
    return make_team

# Coverage configuration
@pytest.fixture(scope='session')
def django_db_setup():
    """Configure database for testing."""
    pass