import pytest
from rest_framework.test import APIRequestFactory
from users.permissions import IsSuperuser

@pytest.mark.django_db
class TestIsSuperuserPermission:
    """Tests for IsSuperuser permission class."""
    
    def test_superuser_has_permission(self, create_superuser):
        """Test that superuser has permission."""
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = create_superuser()
        
        permission = IsSuperuser()
        assert permission.has_permission(request, None) is True
        
    def test_regular_user_denied_permission(self, create_user):
        """Test that regular user is denied permission."""
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = create_user()
        
        permission = IsSuperuser()
        assert permission.has_permission(request, None) is False
    
    def test_anonymus_user_denied_permission(self):
        """Test that anonymous user is denied permission."""
        from django.contrib.auth.models import AnonymousUser
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = AnonymousUser()
        
        permission = IsSuperuser()
        assert permission.has_permission(request, None) is False
    
    def test_none_user_denied_permission(self):
        """Test that None user is denied permission."""
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = None
        
        permission = IsSuperuser()
        assert permission.has_permission(request, None) is False
        
    def test_user_without_is_superuser_attribute_denied(self):
        """Test user missing is_superuser attribute is denied."""
        
        class FakeUser:
            pass 
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = FakeUser()
        
        permission = IsSuperuser()
        assert permission.has_permission(request, None) is False
        
    def test_request_without_user_attribute_denied(self):
        """Test request missing user attribute is denied."""
        factory = APIRequestFactory()
        request = factory.get('/')
        
        # Borra el atributo user
        if hasattr(request, "user"):
            del request.user
        
        permission = IsSuperuser()
        assert permission.has_permission(request, None) is False




    