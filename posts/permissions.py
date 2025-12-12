from rest_framework.permissions import BasePermission

class CanReadPost(BasePermission):
    def has_permission(self, request, view):
        """Permission for list views.
        Alway return True - filtering is handled in get_queryset.
        """
        return True
    
    def has_object_permission(self, request, view, obj):
        """
        Permission for specific post.
        """
        # super users can read all posts
        if request.user and request.user.is_superuser:
            return True

        read_permission = obj.read_permission
        
        # public posts are readable by anyone
        if read_permission == 'public':
            return True

        # check authenticated user
        if not request.user or not request.user.is_authenticated:
            return False
        
        # authenticated posts are readable by any logged-in user
        if read_permission == 'authenticated':
            return True
        
        # team posts are readable by users in the same team, exluceding 'Default' team
        if read_permission == 'team':
            if request.user == obj.author:
                return True
            
            if not request.user.team or not obj.author.team:
                return False

            if request.user.team.name == "Default" or obj.author.team.name == "Default":
                return False
            
            return request.user.team == obj.author.team
        
        # author-only posts are readable only by the author
        if read_permission == 'author':
            return request.user == obj.author
        
        
        return False
    
class CanEditPost(BasePermission):
    def has_permission(self, request, view):
        """
        Check permission for create operations.
        Only aunthenticated users can create posts.
        """
        
        # For post method, require authentication
        if request.method == "POST":
            return request.user and request.user.is_authenticated

        return True
    
    def has_object_permission(self, request, view, obj):
        """
        Check permission for edit operations on specific post.
        """
        # super users can edit all posts
        if request.user and request.user.is_superuser:
            return True

        
        # check authenticated user
        if not request.user or not request.user.is_authenticated:
            return False
        
        write_permission = obj.write_permission
        
        # author-only posts are editable only by the author
        if write_permission == 'author':
            return request.user == obj.author
        
        # team posts are editable by users in the same team, exluceding 'Default' team
        if write_permission == 'team':
            if request.user == obj.author:
                return True
            
            if not request.user.team or not obj.author.team:
                return False
            
            if request.user.team.name == "Default" or obj.author.team.name == "Default":
                return False
            
            return request.user.team == obj.author.team

        if write_permission == 'authenticated':
            # authenticated posts are editable by any logged-in user
            return True
        
        # public posts are not editable by anyone except superusers (handled above)
        return False