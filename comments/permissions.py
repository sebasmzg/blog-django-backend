from rest_framework import permissions
from django.db.models import Q


class CanDeleteComment(permissions.BasePermission):
    
    def has_object_permission(self, request, view, obj):
        """Check if user can delete this specific comment."""
        
        # Superuser can delete any comment
        if request.user.is_superuser:
            return True
        
        # User can only delete their own comments
        if obj.user == request.user:
            return True
        
        return False


class CanViewComment(permissions.BasePermission):
    """
    Permission to view comments.
    Users can view comments on posts they have read access to.
    """
    
    def has_permission(self, request, view):
        """Check if user can view comments (list action)."""
        # Authentication not required to view comments on public posts
        return True
    
    def has_object_permission(self, request, view, obj):
        """Check if user can view this specific comment."""
        post = obj.post
        user = request.user
        
        if user.is_superuser:
            return True
        
        if post.read_permission == 'public':
            return True
        
        if not user.is_authenticated:
            return False
        
        if post.read_permission == 'authenticated':
            return True
        
        if post.read_permission == 'team':
            return post.author.team == user.team
        
        if post.read_permission == 'author':
            return post.author == user
        
        return False


class CanCommentOnPost(permissions.BasePermission):
    message = "You must be authenticated and have view access to comment on this post."

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated
