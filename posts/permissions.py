from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied

class CanReadPost(BasePermission):
    def has_permission(self, request, view):
        return True
    
    def has_object_permission(self, request, view, obj):
       return obj.can_read(request.user)
    
class CanEditPost(BasePermission):
    def has_permission(self, request, view):
        # For post method, require authentication
        if request.method == "POST":
            return request.user and request.user.is_authenticated

        return True
    
    def has_object_permission(self, request, view, obj):        
        return obj.can_write(request.user)
