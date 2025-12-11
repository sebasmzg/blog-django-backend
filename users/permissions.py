from rest_framework.permissions import BasePermission


class IsSuperuser(BasePermission):
    """Custom permission to only allow superusers.
    
    Returns True only if the requesting user is authenticated and is a superuser.
    Safely handles requests without user attributes or users without is_authenticated/is_superuser.
    """
    
    def has_permission(self, request, view):
        """Check if the requesting user is a superuser."""
        return (
            hasattr(request, 'user') and
            getattr(request.user, 'is_authenticated', False) and
            getattr(request.user, 'is_superuser', False)
        )