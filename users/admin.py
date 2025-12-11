from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.core.exceptions import ValidationError
from django.contrib import messages
from users.models import User, Team


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin interface for custom User model."""
    
    list_display = ['email', 'first_name', 'last_name', 'team','is_superuser', 'date_joined']
    list_filter = ['is_superuser', 'is_active', 'team']
    search_fields = ['email', 'team__name', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Team', {'fields': ('team',)}),
        ('Permissions', {
            'fields': ('is_active', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'first_name', 'last_name', 'team'),
        }),
    )
    
    readonly_fields = ['date_joined', 'last_login']


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    """Admin interface for Team model."""
    
    list_display = ['name', 'description', 'member_count', 'created_at', 'updated_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['name']
    
    def member_count(self, obj):
        """Display number of members in the team."""
        return obj.members.count()
    member_count.short_description = 'Members'
    
    def delete_model(self, request, obj):
        """Override delete to prevent deletion of Default team."""
        try:
            obj.delete()
            messages.success(request, f'Team "{obj.name}" was deleted successfully.')
        except ValidationError as e:
            messages.error(request, str(e.message))
    
    def delete_queryset(self, request, queryset):
        """Override bulk delete to prevent deletion of Default team."""
        default_team = queryset.filter(name='Default').first()
        if default_team:
            messages.error(
                request, 
                'Cannot delete the Default team. It is required for system operation.'
            )
            queryset = queryset.exclude(name='Default')
        
        count = queryset.count()
        if count > 0:
            queryset.delete()
            messages.success(request, f'{count} team(s) were deleted successfully.')