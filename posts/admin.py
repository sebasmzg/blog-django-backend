from django.contrib import admin
from django.utils.html import format_html
from django.core.exceptions import ValidationError
from django.contrib import messages
from .models import Post


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    """
    Django Admin configuration for Post model.
    Superusers have full access to all posts regardless of permissions.
    """
    
    list_display = [
        'id',
        'title',
        'author_email',
        'author_team',
        'read_permission',
        'write_permission',
        'likes_count',
        'comments_count',
        'created_at',
        'updated_at',
    ]
    
    list_filter = [
        'read_permission',
        'write_permission',
        'created_at',
        'author__team',
    ]
    
    search_fields = [
        'title',
        'content',
        'author__email',
        'author__first_name',
        'author__last_name',
    ]
    
    readonly_fields = [
        'id',
        'excerpt',
        'created_at',
        'updated_at',
        'likes_count',
        'comments_count',
        'formatted_content',
    ]
    
    fieldsets = (
        ('Post Information', {
            'fields': ('id', 'title', 'author', 'excerpt')
        }),
        ('Content', {
            'fields': ('content', 'formatted_content'),
            'description': 'Post content and preview'
        }),
        ('Permissions', {
            'fields': ('read_permission', 'write_permission'),
            'description': 'Control who can view and edit this post'
        }),
        ('Statistics', {
            'fields': ('likes_count', 'comments_count'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    ordering = ['-created_at']
    date_hierarchy = 'created_at'
    list_per_page = 25
    
    # Superuser can add/change/delete any post
    def has_add_permission(self, request):
        """Superusers can create posts as any author."""
        return request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        """Superusers can edit any post regardless of permissions."""
        return request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        """Superusers can delete any post regardless of permissions."""
        return request.user.is_superuser
    
    def has_view_permission(self, request, obj=None):
        """Superusers can view any post regardless of permissions."""
        return request.user.is_superuser
    
    def save_model(self, request, obj, form, change):
        """
        Validate permissions before saving.
        Prevent team permissions for Default team users.
        """
        # Check if author is on Default team
        if obj.author and obj.author.team and obj.author.team.name == 'Default':
            # Validate read permission
            if obj.read_permission == 'team':
                messages.error(
                    request,
                    f"Cannot set 'team' read permission: "
                    f"User '{obj.author.email}' is on Default team. "
                    f"Default team users cannot use team-based permissions. "
                    f"Please use 'public', 'authenticated', or 'author' instead."
                )
                return  # Don't save
            
            # Validate write permission
            if obj.write_permission == 'team':
                messages.error(
                    request,
                    f"Cannot set 'team' write permission: "
                    f"User '{obj.author.email}' is on Default team. "
                    f"Default team users cannot use team-based permissions. "
                    f"Please use 'author' instead."
                )
                return  # Don't save
        
        super().save_model(request, obj, form, change)
        
    # Custom display methods
    def author_email(self, obj):
        """Display author's email with link to user admin."""
        return format_html(
            '<a href="/admin/users/user/{}/change/">{}</a>',
            obj.author.id,
            obj.author.email
        )
    author_email.short_description = 'Author'
    author_email.admin_order_field = 'author__email'
    
    def author_team(self, obj):
        """Display author's team name with warning for Default team."""
        team_name = obj.author.team.name
        
        return team_name
    
    author_team.short_description = 'Team'
    author_team.admin_order_field = 'author__team__name'
    
    def likes_count(self, obj):
        """Display number of likes."""
        count = obj.likes.count()
        return format_html('<strong>{}</strong> likes', count)
    likes_count.short_description = 'Likes'
    
    def comments_count(self, obj):
        """Display number of comments."""
        count = obj.comments.count()
        return format_html('<strong>{}</strong> comments', count)
    comments_count.short_description = 'Comments'
    
    def formatted_content(self, obj):
        """Display content preview with formatting."""
        if len(obj.content) > 200:
            preview = obj.content[:200] + '...'
        else:
            preview = obj.content
        
        return format_html(
            '<div style="max-width: 600px; padding: 10px; border-left: 3px solid #007bff;">'
            '{}</div>',
            preview
        )
    formatted_content.short_description = 'Excerpt'
    
    # Custom queryset to optimize database queries
    def get_queryset(self, request):
        """
        Optimize queryset with select_related and prefetch_related.
        Superusers see ALL posts.
        """
        queryset = super().get_queryset(request)
        queryset = queryset.select_related('author', 'author__team')
        # queryset = queryset.prefetch_related('likes', 'comments')
        return queryset
    
    
    # Custom actions
    actions = ['make_public', 'make_authenticated', 'make_team', 'make_author']
    
    def make_public(self, request, queryset):
        """Bulk action: Set read permission to public."""
        updated = queryset.update(read_permission='public')
        self.message_user(
            request,
            f'{updated} post(s) successfully set to PUBLIC read permission.'
        )
    make_public.short_description = 'Set read permission to PUBLIC'
    
    def get_form(self, request, obj=None, **kwargs):
        """
        Customize form to filter out 'team' permission for Default team users.
        Works for BOTH create and edit scenarios.
        """
        form = super().get_form(request, obj, **kwargs)
        
        # For CREATE: Check selected author via GET parameter
        author_id = request.GET.get('author') or request.POST.get('author')
        
        # Determine if we should filter team permissions
        should_filter = False
        
        if obj:
            # EDIT mode: check existing post's author
            if obj.author and obj.author.team and obj.author.team.name == 'Default':
                should_filter = True
        elif author_id:
            # CREATE mode: check selected author from form
            from users.models import User
            try:
                author = User.objects.select_related('team').get(pk=author_id)
                if author.team and author.team.name == 'Default':
                    should_filter = True
            except User.DoesNotExist:
                pass
        
        # Apply filtering if needed
        if should_filter:
            # Filter choices for read_permission
            if 'read_permission' in form.base_fields:
                form.base_fields['read_permission'].choices = [
                    choice for choice in Post.PERMISSION_LEVELS
                    if choice[0] != 'team'
                ]
                form.base_fields['read_permission'].help_text = (
                    "⚠️ 'team' permission not available - Author is on Default team"
                )
            
            # Filter choices for write_permission
            if 'write_permission' in form.base_fields:
                form.base_fields['write_permission'].choices = [
                    choice for choice in Post.WRITE_PERMISSION_CHOICES
                    if choice[0] != 'team'
                ]
                form.base_fields['write_permission'].help_text = (
                    "⚠️ 'team' permission not available - Author is on Default team"
                )
        
        return form
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """
        Add warning message when selecting authors from Default team.
        """
        if db_field.name == "author":
            kwargs['help_text'] = (
                "⚠️ If author is on 'Default' team, 'team' permissions will not be available"
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    class Media:
        """
        Add custom JavaScript to dynamically update form when author changes.
        """
        js = ('admin/js/posts_author_check.js',)
    
    # Custom actions
    actions = ['make_public', 'make_authenticated', 'make_team', 'make_author']
    
    def make_team(self, request, queryset):
        """
        Bulk action: Set read permission to team.
        Validates that no posts belong to Default team users.
        """
        # Check if any posts belong to Default team users
        default_team_posts = queryset.filter(author__team__name='Default')
        
        if default_team_posts.exists():
            default_count = default_team_posts.count()
            default_authors = ', '.join(
                default_team_posts.values_list('author__email', flat=True)[:5]
            )
            
            self.message_user(
                request,
                f'Cannot set team permission: {default_count} post(s) '
                f'belong to Default team users ({default_authors}). '
                f'Default team users cannot use team-based permissions. '
                f'Please exclude these posts from selection.',
                level=messages.ERROR
            )
            return
        
        # Update only non-Default team posts
        updated = queryset.update(read_permission='team')
        self.message_user(
            request,
            f'{updated} post(s) successfully set to TEAM read permission.'
        )
    make_team.short_description = 'Set read permission to TEAM'
    
    def make_author(self, request, queryset):
        """Bulk action: Set read permission to author."""
        updated = queryset.update(read_permission='author')
        self.message_user(
            request,
            f'{updated} post(s) successfully set to AUTHOR read permission.'
        )
    make_author.short_description = 'Set read permission to AUTHOR'