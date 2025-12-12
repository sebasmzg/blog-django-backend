"""Tests for post permission classes."""
import pytest
from rest_framework.test import APIRequestFactory
from rest_framework.exceptions import PermissionDenied
from posts.permissions import CanReadPost, CanEditPost


@pytest.mark.django_db
class TestCanReadPostPermission:
    """Tests for CanReadPost permission class."""
    
    def test_public_post_readable_by_anonymous_user(self, public_post, api_client):
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = api_client.handler._force_user if hasattr(api_client.handler, '_force_user') else None
        
        from django.contrib.auth.models import AnonymousUser
        request.user = AnonymousUser()
        
        permission = CanReadPost()
        
        # For list view (has_permission)
        assert permission.has_permission(request, None) is True
        
        # For detail view (has_object_permission)
        assert permission.has_object_permission(request, None, public_post) is True
    
    def test_public_post_readable_by_authenticated_user(self, public_post, authenticated_client):
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = authenticated_client.user
        
        permission = CanReadPost()
        assert permission.has_object_permission(request, None, public_post) is True
    
    def test_authenticated_post_not_readable_by_anonymous(self, authenticated_post):
        from django.contrib.auth.models import AnonymousUser
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = AnonymousUser()
        
        permission = CanReadPost()
        assert permission.has_object_permission(request, None, authenticated_post) is False
    
    def test_authenticated_post_readable_by_any_authenticated_user(self, authenticated_post, create_user):
        random_user = create_user(email='random@test.com')
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = random_user
        
        permission = CanReadPost()
        assert permission.has_object_permission(request, None, authenticated_post) is True
    
    def test_team_post_not_readable_by_different_team_user(self, team_post, create_user, create_team):
        other_team = create_team(name='Other Team')
        outsider = create_user(email='outsider@test.com', team=other_team)
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = outsider
        
        permission = CanReadPost()
        assert permission.has_object_permission(request, None, team_post) is False
    
    def test_team_post_readable_by_same_team_member(self, team_post, create_user):
        """Test that users on same team can read team posts."""
        # team_post author is on 'Dev Team'
        team_member = create_user(email='member@test.com', team=team_post.author.team)
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = team_member
        
        permission = CanReadPost()
        assert permission.has_object_permission(request, None, team_post) is True
    
    def test_team_post_readable_by_author(self, team_post):
        """Test that post author can read their own team post."""
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = team_post.author
        
        permission = CanReadPost()
        assert permission.has_object_permission(request, None, team_post) is True
    
    def test_author_only_post_only_readable_by_author(self, author_only_post, create_user):
        """Test that only author can read author-only posts."""
        other_user = create_user(email='other@test.com')
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = other_user
        
        permission = CanReadPost()
        assert permission.has_object_permission(request, None, author_only_post) is False
        
        # But author can read
        request.user = author_only_post.author
        assert permission.has_object_permission(request, None, author_only_post) is True
    
    def test_superuser_can_read_any_post(self, author_only_post, create_superuser):
        """Test that superuser bypasses all read permission checks."""
        superuser = create_superuser(email='admin@test.com')
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = superuser
        
        permission = CanReadPost()
        
        # Superuser can read author-only post
        assert permission.has_object_permission(request, None, author_only_post) is True


@pytest.mark.django_db
class TestCanEditPostPermission:
    """Tests for CanEditPost permission class."""
    
    def test_anonymous_cannot_edit_any_post(self, create_post, create_user):
        from django.contrib.auth.models import AnonymousUser
        
        author = create_user(email='author@test.com')
        post = create_post(author=author, write_permission='author')
        
        factory = APIRequestFactory()
        request = factory.put('/')
        request.user = AnonymousUser()
        
        permission = CanEditPost()
        assert permission.has_object_permission(request, None, post) is False
        
    def test_author_can_edit_own_post(self, create_post, create_user):
        author = create_user(email='author@test.com')
        post = create_post(author=author, write_permission='author')
        
        factory = APIRequestFactory()
        request = factory.put('/')
        request.user = author
        
        permission = CanEditPost()
        assert permission.has_object_permission(request, None, post) is True

    def test_non_author_cannot_edit_author_only_post(self, create_post, create_user):
        author = create_user(email='author@test.com')
        other_user = create_user(email='other@test.com')
        
        post = create_post(author=author, write_permission='author')
        
        factory = APIRequestFactory()
        request = factory.put('/')
        request.user = other_user
        
        permission = CanEditPost()
        assert permission.has_object_permission(request, None, post) is False
    
    def test_team_write_post_editable_by_same_team_member(self, create_post, create_user, create_team):
        """Test that team members can edit team write posts."""
        team = create_team(name='Engineering')
        author = create_user(email='author@test.com', team=team)
        team_member = create_user(email='member@test.com', team=team)
        
        post = create_post(
            author=author,
            read_permission='team',
            write_permission='team'
        )
        
        factory = APIRequestFactory()
        request = factory.put('/')
        request.user = team_member
        
        permission = CanEditPost()
        assert permission.has_object_permission(request, None, post) is True
    
    def test_team_write_post_not_editable_by_different_team(self, create_post, create_user, create_team):
        """Test that users from different teams cannot edit team write posts."""
        team_a = create_team(name='Team A')
        team_b = create_team(name='Team B')
        
        author = create_user(email='author@test.com', team=team_a)
        outsider = create_user(email='outsider@test.com', team=team_b)
        
        post = create_post(
            author=author,
            write_permission='team'
        )
        
        factory = APIRequestFactory()
        request = factory.put('/')
        request.user = outsider
        
        permission = CanEditPost()
        assert permission.has_object_permission(request, None, post) is False
    
    def test_author_write_post_only_editable_by_author(self, create_post, create_user):
        """Test that only author can edit author write posts."""
        author = create_user(email='author@test.com')
        other_user = create_user(email='other@test.com')
        
        post = create_post(
            author=author,
            write_permission='author'
        )
        
        factory = APIRequestFactory()
        request = factory.put('/')
        
        # Other user cannot edit
        request.user = other_user
        permission = CanEditPost()
        assert permission.has_object_permission(request, None, post) is False
        
        # Author can edit
        request.user = author
        assert permission.has_object_permission(request, None, post) is True
    
    def test_superuser_can_edit_any_post(self, author_only_post, create_superuser):
        """Test that superuser bypasses all write permission checks."""
        superuser = create_superuser(email='admin@test.com')
        
        factory = APIRequestFactory()
        request = factory.put('/')
        request.user = superuser
        
        permission = CanEditPost()
        assert permission.has_object_permission(request, None, author_only_post) is True


@pytest.mark.django_db
class TestPermissionHierarchy:
    """Tests for hierarchical permission dependency."""
    
    def test_public_read_includes_all_higher_levels(self, public_post, create_user, create_team):
        """Test that public read means everyone can read (all levels)."""
        from django.contrib.auth.models import AnonymousUser
        
        # Create users from different levels
        anonymous = AnonymousUser()
        authenticated_user = create_user(email='auth@test.com')
        team = create_team(name='Team')
        team_user = create_user(email='team@test.com', team=team)
        
        factory = APIRequestFactory()
        permission = CanReadPost()
        
        # All should have access
        for user in [anonymous, authenticated_user, team_user, public_post.author]:
            request = factory.get('/')
            request.user = user
            assert permission.has_object_permission(request, None, public_post) is True
    
    def test_authenticated_read_includes_team_and_author(self, authenticated_post, create_user, create_team):
        """Test that authenticated read includes team and author levels."""
        from django.contrib.auth.models import AnonymousUser
        
        anonymous = AnonymousUser()
        random_auth_user = create_user(email='random@test.com')
        team = create_team(name='Team')
        team_user = create_user(email='team@test.com', team=team)
        
        factory = APIRequestFactory()
        permission = CanReadPost()
        
        # Anonymous cannot access
        request = factory.get('/')
        request.user = anonymous
        assert permission.has_object_permission(request, None, authenticated_post) is False
        
        # All authenticated users can access
        for user in [random_auth_user, team_user, authenticated_post.author]:
            request = factory.get('/')
            request.user = user
            assert permission.has_object_permission(request, None, authenticated_post) is True
    
    def test_team_read_includes_author(self, team_post, create_user):
        """Test that team read includes author level."""
        from django.contrib.auth.models import AnonymousUser
        
        # Create different users
        anonymous = AnonymousUser()
        outsider = create_user(email='outsider@test.com')
        team_member = create_user(email='member@test.com', team=team_post.author.team)
        
        factory = APIRequestFactory()
        permission = CanReadPost()
        
        # Anonymous and outsider cannot access
        for user in [anonymous, outsider]:
            request = factory.get('/')
            request.user = user
            assert permission.has_object_permission(request, None, team_post) is False
        
        # Team member and author can access
        for user in [team_member, team_post.author]:
            request = factory.get('/')
            request.user = user
            assert permission.has_object_permission(request, None, team_post) is True
    
    def test_permission_level_ordering(self):
        """Test that permission hierarchy values are correctly ordered."""
        from posts.models import Post
        
        h = Post.PERMISSION_HIERARCHY
        assert h['public'] < h['authenticated'] < h['team'] < h['author']

@pytest.mark.django_db
class TestDefaultTeamExclusion:
    """Tests to verify Default Team is excluded from team permissions."""
    
    def test_default_team_post_not_readable_by_other_default_team_users(self, create_user, create_post, create_team):
        """Test that users on Default Team cannot read team posts from other Default Team users."""
        # Get Default Team (created by migration)
        from users.models import Team
        default_team = Team.objects.get(name='Default')
        
        # Both users are on Default Team
        author = create_user(email='author@test.com', team=default_team)
        other_user = create_user(email='other@test.com', team=default_team)
        
        # Create post with team read permission
        post = create_post(
            author=author,
            read_permission='team'
        )
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = other_user
        
        permission = CanReadPost()
        # Should NOT have access (Default Team is excluded)
        assert permission.has_object_permission(request, None, post) is False
    
    def test_default_team_post_not_editable_by_other_default_team_users(self, create_user, create_post, create_team):
        """Test that users on Default Team cannot edit team posts from other Default Team users."""
        from users.models import Team
        default_team = Team.objects.get(name='Default')
        
        author = create_user(email='author@test.com', team=default_team)
        other_user = create_user(email='other@test.com', team=default_team)
        
        post = create_post(
            author=author,
            write_permission='team'
        )
        
        factory = APIRequestFactory()
        request = factory.put('/')
        request.user = other_user
        
        permission = CanEditPost()
        # Should NOT have access (Default Team is excluded)
        assert permission.has_object_permission(request, None, post) is False
    
    def test_specific_team_post_readable_by_same_team_member(self, create_user, create_post, create_team):
        """Test that specific team posts work correctly (not Default Team)."""
        # Create a SPECIFIC team (not Default)
        engineering = create_team(name='Engineering')
        
        author = create_user(email='author@test.com', team=engineering)
        team_member = create_user(email='member@test.com', team=engineering)
        
        post = create_post(
            author=author,
            read_permission='team'
        )
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = team_member
        
        permission = CanReadPost()
        # Should have access (same specific team)
        assert permission.has_object_permission(request, None, post) is True
    
    def test_author_on_default_team_cannot_set_team_permissions(self, create_user, create_post):
        """Test that posts by Default Team authors with team permissions deny all access except author."""
        from users.models import Team
        default_team = Team.objects.get(name='Default')
        
        author = create_user(email='author@test.com', team=default_team)
        other_default_user = create_user(email='other@test.com', team=default_team)
        
        post = create_post(
            author=author,
            read_permission='team',
            write_permission='team'
        )
        
        factory = APIRequestFactory()
        permission_read = CanReadPost()
        permission_write = CanEditPost()
        
        # Other Default Team user cannot read or write
        request = factory.get('/')
        request.user = other_default_user
        assert permission_read.has_object_permission(request, None, post) is False
        assert permission_write.has_object_permission(request, None, post) is False
        
        # Only author can access
        request.user = author
        assert permission_read.has_object_permission(request, None, post) is True
        assert permission_write.has_object_permission(request, None, post) is True


@pytest.mark.django_db
class TestEdgeCases:
    """Tests for edge cases and error scenarios."""
    
    def test_unauthenticated_user_has_permission_returns_true_for_list(self):
        """Test that has_permission returns True for list views (filtering done in queryset)."""
        from django.contrib.auth.models import AnonymousUser
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = AnonymousUser()
        
        permission = CanReadPost()
        # List view should return True (filtering happens in get_queryset)
        assert permission.has_permission(request, None) is True
    
    def test_authenticated_required_for_create(self, api_client):
        """Test that authentication is required to create posts."""
        from django.contrib.auth.models import AnonymousUser
        
        factory = APIRequestFactory()
        request = factory.post('/')
        request.user = AnonymousUser()
        
        permission = CanEditPost()
        # Anonymous user cannot create
        assert permission.has_permission(request, None) is False
    
    def test_user_with_default_team_can_still_read_public_posts(self, public_post, create_user):
        """Test that users without team assignment can read public posts."""
        user = create_user(email='noteam@test.com')
        user.save()
        
        factory = APIRequestFactory()
        request = factory.get('/')
        request.user = user
        
        permission = CanReadPost()
        assert permission.has_object_permission(request, None, public_post) is True
        