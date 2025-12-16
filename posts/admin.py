from django.contrib import admin
from django.utils.html import format_html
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
        """Display author's team name."""
        return obj.author.team.name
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
    
    def make_authenticated(self, request, queryset):
        """Bulk action: Set read permission to authenticated."""
        updated = queryset.update(read_permission='authenticated')
        self.message_user(
            request,
            f'{updated} post(s) successfully set to AUTHENTICATED read permission.'
        )
    make_authenticated.short_description = 'Set read permission to AUTHENTICATED'
    
    def make_team(self, request, queryset):
        """Bulk action: Set read permission to team."""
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