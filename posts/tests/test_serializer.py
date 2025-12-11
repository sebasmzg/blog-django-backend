import pytest
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.mark.django_db
class TestPostSerializer:
    """Tests for PostSerializer."""

    pass