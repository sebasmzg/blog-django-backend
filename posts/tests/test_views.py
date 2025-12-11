import pytest
from django.contrib.auth import get_user_model
from rest_framework import status

User = get_user_model()


@pytest.mark.django_db
class TestPostViewSet:
    """Tests for PostViewSet endpoints."""
    
    pass