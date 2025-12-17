import pytest
from faker import Faker
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient
from django.test import Client
from django.contrib.auth import get_user_model

fake = Faker()
User = get_user_model()

@pytest.fixture(scope='session')
def django_db_setup(django_db_setup, django_db_blocker):
    """
    Configuración inicial de base de datos de pruebas.
    Crea el Default Team ANTES de cualquier test.
    """
    with django_db_blocker.unblock():
        from users.models import Team
        
        # Crear Default Team si no existe
        Team.objects.get_or_create(
            name='Default',
            defaults={'description': 'Default team for new users'}
        )
        
@pytest.fixture
def api_client():
    """Return a DRF API client for tests."""
    return APIClient()


@pytest.fixture
def admin_client(create_superuser):
    """Return a logged-in Django admin client (session-based)."""
    superuser = create_superuser(email="admin@test.com", password="AdminPass123!")
    client = Client()
    client.force_login(superuser)
    client.user = superuser
    return client


@pytest.fixture
def create_user(db):
    def make_user(email=None, password="TestPass123!", team=None, **kwargs):
        if not email:
            email = fake.email()

        if team is None:
            from users.models import Team

            team, _ = Team.objects.get_or_create(
                name="Default", defaults={"description": "Default team for new users"}
            )

        return User.objects.create_user(
            email=email, password=password, team=team, **kwargs
        )

    return make_user


@pytest.fixture
def create_superuser(db):
    """Factory fixture for creating superusers."""

    def make_superuser(email=None, password="AdminPass123!", team=None, **kwargs):
        if not email:
            email = "admin@example.com"

        if team is None:
            from users.models import Team

            team, _ = Team.objects.get_or_create(
                name="Default", defaults={"description": "Default team for new users"}
            )

        return User.objects.create_superuser(
            email=email, password=password, team=team, **kwargs
        )

    return make_superuser


@pytest.fixture
def authenticated_client(create_user):
    """Provide an authenticated API client."""
    user = create_user(email=fake.email(), password="TestPass123!")
    token, _ = Token.objects.get_or_create(user=user)

    client = APIClient()
    client.force_authenticate(user=user, token=token)

    client.user = user
    client.token = token

    return client


@pytest.fixture
def superuser_client(create_superuser):
    """Provide a superuser authenticated API client. with superuser"""
    superuser = create_superuser(email=fake.email(), password="AdminPass123")
    token, _ = Token.objects.get_or_create(user=superuser)

    client = APIClient()
    client.force_authenticate(user=superuser, token=token)

    client.user = superuser
    client.token = token

    return client


@pytest.fixture
def create_team(db):
    """Factory fixture for creating teams."""
    from users.models import Team

    def make_team(name=None, description=""):
        if not name:
            import uuid

            name = f"Team {uuid.uuid4().hex[:8]}"  # example name: Team a1b2c3d4

        return Team.objects.create(name=name, description=description)

    return make_team

@pytest.fixture
def create_post(db):
    from posts.models import Post

    def _create_post(
        author,
        title="Test Post",
        content="This is a test post content." * 10,
        read_permission="public",
        write_permission="author",
        **kwargs,
    ):
        if not author:
            author = create_user()
        if not title:
            title = fake.sentence()
        if not content:
            content = fake.paragraph()
            
        return Post.objects.create(
            author=author,
            title=title,
            content=content,
            read_permission=read_permission,
            write_permission=write_permission,
            **kwargs,
        )

    return _create_post