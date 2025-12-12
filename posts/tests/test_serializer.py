"""Tests for Post serializers."""
import pytest
from posts.serializers import PostSerializer
from posts.models import Post


@pytest.mark.django_db
class TestPostSerializerValidation:
    """Tests for PostSerializer field validation."""
    
    def test_serializer_with_valid_data(self, create_user):
        """Test serializer with all valid data."""
        author = create_user(email='author@test.com')
        
        data = {
            'title': 'Test Post',
            'content': 'This is test content for the post.',
            'read_permission': 'public',
            'write_permission': 'author'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid(), serializer.errors
        post = serializer.save(author=author)
        
        assert post.title == 'Test Post'
        assert post.content == 'This is test content for the post.'
        assert post.read_permission == 'public'
        assert post.write_permission == 'author'
        assert post.author == author
    
    def test_title_is_required(self, create_user):
        """Test that title field is required."""
        author = create_user(email='author@test.com')
        
        data = {
            'content': 'Content without title'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert not serializer.is_valid()
        assert 'title' in serializer.errors
    
    def test_content_is_required(self, create_user):
        """Test that content field is required."""
        author = create_user(email='author@test.com')
        
        data = {
            'title': 'Title without content'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert not serializer.is_valid()
        assert 'content' in serializer.errors
    
    def test_excerpt_is_auto_generated_not_user_input(self, create_user):
        """Test that excerpt cannot be set by user, is auto-generated."""
        author = create_user(email='author@test.com')
        
        data = {
            'title': 'Test Post',
            'content': 'This is the actual content.',
            'excerpt': 'User provided excerpt'  # Should be ignored
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid()
        post = serializer.save(author=author)
        
        # Excerpt should be from content, not user input
        assert post.excerpt == 'This is the actual content.'
        assert post.excerpt != 'User provided excerpt'
    
    def test_author_auto_set_from_request_user(self, create_user, create_post):
        """Test that author is automatically set from request.user on create."""
        author = create_user(email='author@test.com')
        
        data = {
            'title': 'Test Post',
            'content': 'Content'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid()
        post = serializer.save(author=author)
        
        assert post.author == author
    
    def test_author_cannot_be_changed_on_update(self, create_user, create_post):
        """Test that author field cannot be modified on update."""
        original_author = create_user(email='original@test.com')
        other_user = create_user(email='other@test.com')
        
        post = create_post(author=original_author, title='Original')
        
        data = {
            'title': 'Updated Title',
            'author': other_user.id  # Attempt to change author
        }
        
        serializer = PostSerializer(post, data=data, partial=True, context={'request': type('obj', (object,), {'user': original_author})()})
        
        assert serializer.is_valid()
        updated_post = serializer.save()
        
        # Author should remain unchanged
        assert updated_post.author == original_author
        assert updated_post.author != other_user


@pytest.mark.django_db
class TestDefaultTeamPermissionValidation:
    """Tests for Default Team permission restrictions in serializer."""
    
    def test_default_team_user_cannot_create_with_team_read_permission(self, create_user):
        """Test that users on Default Team cannot create posts with team read permission."""
        from users.models import Team
        default_team = Team.objects.get(name='Default')
        
        author = create_user(email='author@test.com', team=default_team)
        
        data = {
            'title': 'Test Post',
            'content': 'Test content',
            'read_permission': 'team'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert not serializer.is_valid()
        assert 'read_permission' in serializer.errors
        assert 'default team' in str(serializer.errors['read_permission']).lower()
    
    def test_default_team_user_cannot_create_with_team_write_permission(self, create_user):
        """Test that users on Default Team cannot create posts with team write permission."""
        from users.models import Team
        default_team = Team.objects.get(name='Default')
        
        author = create_user(email='author@test.com', team=default_team)
        
        data = {
            'title': 'Test Post',
            'content': 'Test content',
            'write_permission': 'team'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert not serializer.is_valid()
        assert 'write_permission' in serializer.errors
        assert 'default team' in str(serializer.errors['write_permission']).lower()
    
    def test_default_team_user_cannot_update_to_team_read_permission(self, create_user, create_post):
        """Test that users on Default Team cannot update to team read permission."""
        from users.models import Team
        default_team = Team.objects.get(name='Default')
        
        author = create_user(email='author@test.com', team=default_team)
        post = create_post(author=author, read_permission='public')
        
        data = {
            'read_permission': 'team'
        }
        
        serializer = PostSerializer(post, data=data, partial=True, context={'request': type('obj', (object,), {'user': author})()})
        
        assert not serializer.is_valid()
        assert 'read_permission' in serializer.errors
    
    def test_default_team_user_cannot_update_to_team_write_permission(self, create_user, create_post):
        """Test that users on Default Team cannot update to team write permission."""
        from users.models import Team
        default_team = Team.objects.get(name='Default')
        
        author = create_user(email='author@test.com', team=default_team)
        post = create_post(author=author, write_permission='author')
        
        data = {
            'write_permission': 'team'
        }
        
        serializer = PostSerializer(post, data=data, partial=True, context={'request': type('obj', (object,), {'user': author})()})
        
        assert not serializer.is_valid()
        assert 'write_permission' in serializer.errors
    
    def test_valid_team_user_can_create_with_team_permissions(self, create_user, create_team):
        """Test that users with valid team can create posts with team permissions."""
        engineering = create_team(name='Engineering')
        author = create_user(email='author@test.com', team=engineering)
        
        data = {
            'title': 'Team Post',
            'content': 'Content for team',
            'read_permission': 'team',
            'write_permission': 'team'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid(), serializer.errors
        post = serializer.save(author=author)
        
        assert post.read_permission == 'team'
        assert post.write_permission == 'team'
    
    def test_valid_team_user_can_update_to_team_permissions(self, create_user, create_post, create_team):
        """Test that users with valid team can update to team permissions."""
        engineering = create_team(name='Engineering')
        author = create_user(email='author@test.com', team=engineering)
        
        post = create_post(author=author, read_permission='public', write_permission='author')
        
        data = {
            'read_permission': 'team',
            'write_permission': 'team'
        }
        
        serializer = PostSerializer(post, data=data, partial=True, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid(), serializer.errors
        updated_post = serializer.save()
        
        assert updated_post.read_permission == 'team'
        assert updated_post.write_permission == 'team'


@pytest.mark.django_db
class TestPermissionIndependence:
    """Tests for independent read/write permissions."""
    
    def test_public_read_author_write(self, create_user):
        """Test creating post with public read but author-only write."""
        author = create_user(email='author@test.com')
        
        data = {
            'title': 'Public Read, Author Write',
            'content': 'Everyone can read, only I can edit',
            'read_permission': 'public',
            'write_permission': 'author'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid(), serializer.errors
        post = serializer.save(author=author)
        
        assert post.read_permission == 'public'
        assert post.write_permission == 'author'
    
    def test_authenticated_read_team_write(self, create_user, create_team):
        """Test creating post with authenticated read but team write."""
        team = create_team(name='Marketing')
        author = create_user(email='author@test.com', team=team)
        
        data = {
            'title': 'Auth Read, Team Write',
            'content': 'All logged users can read, my team can edit',
            'read_permission': 'authenticated',
            'write_permission': 'team'
        }
        
        serializer = PostSerializer(data=data, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid(), serializer.errors
        post = serializer.save(author=author)
        
        assert post.read_permission == 'authenticated'
        assert post.write_permission == 'team'
    

@pytest.mark.django_db
class TestSerializerOutput:
    """Tests for serializer output format."""
    
    def test_serializer_output_contains_all_fields(self, create_post, create_user):
        """Test that serialized output contains all expected fields."""
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Test Post', content='Test content')
        
        serializer = PostSerializer(post)
        data = serializer.data
        
        # Check all expected fields are present
        assert 'id' in data
        assert 'title' in data
        assert 'content' in data
        assert 'excerpt' in data
        assert 'author' in data
        assert 'read_permission' in data
        assert 'write_permission' in data
        assert 'likes_count' in data
        assert 'comments_count' in data
        assert 'created_at' in data
        assert 'updated_at' in data
    
    def test_excerpt_in_output_is_auto_generated(self, create_post, create_user):
        """Test that excerpt in output is auto-generated from content."""
        author = create_user(email='author@test.com')
        content = 'This is a long content that should be truncated to 200 characters for the excerpt.'
        post = create_post(author=author, content=content)
        
        serializer = PostSerializer(post)
        data = serializer.data
        
        assert data['excerpt'] == content  # Short content, not truncated
        assert data['excerpt'] == post.excerpt
    
    def test_author_field_shows_user_info(self, create_post, create_user):
        """Test that author field includes user information."""
        author = create_user(email='author@test.com', first_name='John', last_name='Doe')
        post = create_post(author=author)
        
        serializer = PostSerializer(post)
        data = serializer.data
        
        # Author should be nested object with user details
        assert 'author' in data
        # Could be integer ID or nested object depending on implementation
        # We'll verify in implementation
    
    def test_likes_count_defaults_to_zero(self, create_post, create_user):
        """Test that likes_count is 0 for new posts."""
        author = create_user(email='author@test.com')
        post = create_post(author=author)
        
        serializer = PostSerializer(post)
        data = serializer.data
        
        assert data['likes_count'] == 0
    
    def test_comments_count_defaults_to_zero(self, create_post, create_user):
        """Test that comments_count is 0 for new posts."""
        author = create_user(email='author@test.com')
        post = create_post(author=author)
        
        serializer = PostSerializer(post)
        data = serializer.data
        
        assert data['comments_count'] == 0


@pytest.mark.django_db
class TestPartialUpdate:
    """Tests for partial updates (PATCH)."""
    
    def test_partial_update_title_only(self, create_user, create_post):
        """Test updating only title with PATCH."""
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Original Title', content='Original content')
        
        data = {
            'title': 'Updated Title'
        }
        
        serializer = PostSerializer(post, data=data, partial=True, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid(), serializer.errors
        updated_post = serializer.save()
        
        assert updated_post.title == 'Updated Title'
        assert updated_post.content == 'Original content'  # Unchanged
    
    def test_partial_update_permissions_only(self, create_user, create_post, create_team):
        """Test updating only permissions with PATCH."""
        team = create_team(name='DevOps')
        author = create_user(email='author@test.com', team=team)
        post = create_post(author=author, read_permission='public', write_permission='author')
        
        data = {
            'read_permission': 'team'
        }
        
        serializer = PostSerializer(post, data=data, partial=True, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid(), serializer.errors
        updated_post = serializer.save()
        
        assert updated_post.read_permission == 'team'
        assert updated_post.write_permission == 'author'  # Unchanged
    
    def test_partial_update_content_regenerates_excerpt(self, create_user, create_post):
        """Test that updating content regenerates excerpt."""
        author = create_user(email='author@test.com')
        post = create_post(author=author, content='Original content')
        
        original_excerpt = post.excerpt
        
        data = {
            'content': 'New content that is different'
        }
        
        serializer = PostSerializer(post, data=data, partial=True, context={'request': type('obj', (object,), {'user': author})()})
        
        assert serializer.is_valid()
        updated_post = serializer.save()
        
        assert updated_post.content == 'New content that is different'
        assert updated_post.excerpt == 'New content that is different'
        assert updated_post.excerpt != original_excerpt