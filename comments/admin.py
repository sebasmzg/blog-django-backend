from django.contrib import admin
from .models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    
    list_display = ['id', 'user', 'post', 'content_preview', 'created_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['content', 'user__email', 'post__title']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['user', 'post']
    
    def content_preview(self, obj):
        """Show first 50 characters of content."""
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    
    content_preview.short_description = 'Content'