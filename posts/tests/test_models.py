import pytest
from django.contrib.auth import get_user_model
from posts.models import Post

User = get_user_model()


@pytest.mark.django_db
class TestPostModel:
    """Tests for Post model structure and behavior."""
    
    def test_post_creation_with_all_required_fields(self, create_post, create_user):
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Test Post', content='Test content')
        
        assert post.id is not None
        assert post.author == author
        assert post.title == 'Test Post'
        assert post.content == 'Test content'
        assert post.created_at is not None
        assert post.updated_at is not None
    
    def test_post_str_method_returns_title(self, public_post):
        assert str(public_post) == 'Public Post'
    
    def test_excerpt_auto_generated_from_content(self, create_post, create_user):
        author = create_user(email='author@test.com')
        long_content = 'This is a test content. ' * 20
        post = create_post(author=author, content=long_content)
        
        assert post.excerpt is not None
        assert len(post.excerpt) > 0
        assert post.excerpt.startswith('This is a test content.')
    
    def test_excerpt_truncated_at_200_chars(self, post_with_long_content):
        assert len(post_with_long_content.excerpt) == 200
        assert post_with_long_content.content[:200] == post_with_long_content.excerpt
    
    def test_excerpt_not_truncated_if_content_short(self, create_post, create_user):
        author = create_user(email='author@test.com')
        post = create_post(author=author, content='Short content')
        
        assert post.excerpt == 'Short content'
        assert len(post.excerpt) < 200
    
    def test_default_read_permission_is_public(self, public_post):
        assert public_post.read_permission == 'public'
    
    def test_default_write_permission_is_author(self, public_post):
        assert public_post.write_permission == 'author'
        
    def test_likes_count_is_not_editable_field(self):
        likes_count_field = Post._meta.get_field('likes_count')
        assert likes_count_field.editable is False
    
    def test_comments_count_is_not_editable_field(self):
        comments_count_field = Post._meta.get_field('comments_count')
        assert comments_count_field.editable is False 
    
    def test_likes_count_is_not_editable_field(self):
        likes_count_field = Post._meta.get_field('likes_count')
        assert likes_count_field.editable is False
    
    def test_comments_count_is_not_editable_field(self):
        """Test that comments_count field is marked as not editable."""
        comments_count_field = Post._meta.get_field('comments_count')
        assert comments_count_field.editable is False
    
    def test_permission_choices_are_valid(self, create_post, create_user):
        author = create_user(email='author@test.com')
        valid_permissions = ['public', 'authenticated', 'team', 'author']
        
        for permission in valid_permissions:
            post = create_post(
                author=author,
                read_permission=permission,
                write_permission=permission
            )
            assert post.read_permission == permission
            assert post.write_permission == permission
    
    def test_permission_hierarchy_constant_defined(self):
        expected = {
            'public': 0,
            'authenticated': 1,
            'team': 2,
            'author': 3,
        }
        assert Post.PERMISSION_HIERARCHY == expected
    
    def test_permission_levels_constant_defined(self):
        expected = [
            ('public', 'Public'),
            ('authenticated', 'Authenticated'),
            ('team', 'Team'),
            ('author', 'Author'),
        ]
        assert Post.PERMISSION_LEVELS == expected
    
    def test_author_foreign_key_references_user_model(self,create_user,create_post, public_post):
        user = create_user(email="public_author@test.com")
        public_post = create_post(author=user)
        assert isinstance(public_post.author, User)
        assert public_post.author.email == 'public_author@test.com'
    
    def test_author_cascade_delete_deletes_posts(self, create_post, create_user):
        author = create_user(email='author@test.com')
        post1 = create_post(author=author)
        post2 = create_post(author=author)
        
        post1_id = post1.id
        post2_id = post2.id
        
        author.delete()
        
        assert not Post.objects.filter(id=post1_id).exists()
        assert not Post.objects.filter(id=post2_id).exists()
    
    def test_created_at_auto_populated(self, public_post):
        assert public_post.created_at is not None
        
        import time
        original_created = public_post.created_at
        time.sleep(0.1)
        
        public_post.title = 'Updated Title'
        public_post.save()
        public_post.refresh_from_db()
        
        assert public_post.created_at == original_created
    
    def test_updated_at_auto_updates(self, public_post):
        original_updated = public_post.updated_at
        
        import time
        time.sleep(0.1)
        
        public_post.title = 'Updated Title'
        public_post.save()
        public_post.refresh_from_db()
        
        assert public_post.updated_at > original_updated
    
    def test_post_ordering_by_created_at_desc(self, create_post, create_user):
        author = create_user(email='author@test.com')
        
        import time
        post1 = create_post(author=author, title='First')
        time.sleep(0.1)
        post2 = create_post(author=author, title='Second')
        time.sleep(0.1)
        post3 = create_post(author=author, title='Third')
        
        posts = list(Post.objects.all())
        
        assert posts[0].id == post3.id
        assert posts[1].id == post2.id
        assert posts[2].id == post1.id
    
    def test_excerpt_regenerates_on_content_update(self, create_post, create_user):
        author = create_user(email='author@test.com')
        post = create_post(author=author, content='Original content')
        
        assert post.excerpt == 'Original content'
        
        post.content = 'Updated content that is different'
        post.save()
        post.refresh_from_db()
        
        assert post.excerpt == 'Updated content that is different'
    
    def test_post_can_have_different_read_write_permissions(self, create_post, create_user):
        author = create_user(email='author@test.com')
        post = create_post(
            author=author,
            read_permission='public',
            write_permission='author'
        )
        
        assert post.read_permission == 'public'
        assert post.write_permission == 'author'
    
    def test_multiple_posts_by_same_author(self, create_post, create_user):
        author = create_user(email='author@test.com')
        posts = [create_post(author=author, title=f'Post {i}') for i in range(5)]
        
        assert Post.objects.filter(author=author).count() == 5
        for post in posts:
            assert post.author == author
    
    def test_post_meta_db_table_name(self):
        assert Post._meta.db_table == 'posts'
    
    def test_excerpt_is_not_editable_field(self):
        excerpt_field = Post._meta.get_field('excerpt')
        assert excerpt_field.editable is False
    
    def test_title_max_length_200(self):
        title_field = Post._meta.get_field('title')
        assert title_field.max_length == 200
    
    def test_excerpt_max_length_200(self):
        excerpt_field = Post._meta.get_field('excerpt')
        assert excerpt_field.max_length == 200
    
    def test_content_is_text_field(self):
        content_field = Post._meta.get_field('content')
        assert content_field.__class__.__name__ == 'TextField'
    
    def test_read_permission_field_has_choices(self):
        read_perm_field = Post._meta.get_field('read_permission')
        assert read_perm_field.choices == Post.PERMISSION_LEVELS
    
    def test_write_permission_field_has_choices(self):
        write_perm_field = Post._meta.get_field('write_permission')
        assert write_perm_field.choices == Post.WRITE_PERMISSION_CHOICES
        
    def test_increment_likes_count(self, public_post):
        assert public_post.likes_count == 0
        
        public_post.increment_likes_count()
        assert public_post.likes_count == 1
        
        public_post.increment_likes_count()
        assert public_post.likes_count == 2
    
    def test_decrement_likes_count(self, public_post):
        public_post.likes_count = 5
        public_post.save()
        
        public_post.decrement_likes_count()
        assert public_post.likes_count == 4
        
        public_post.decrement_likes_count()
        assert public_post.likes_count == 3
    
    def test_increment_comments_count(self, public_post):
        assert public_post.comments_count == 0
        
        public_post.increment_comments_count()
        assert public_post.comments_count == 1
        
        public_post.increment_comments_count()
        assert public_post.comments_count == 2
    
    def test_decrement_comments_count(self, public_post):
        public_post.comments_count = 5
        public_post.save()
        
        public_post.decrement_comments_count()
        assert public_post.comments_count == 4
        
        public_post.decrement_comments_count()
        assert public_post.comments_count == 3


@pytest.mark.django_db
class TestPostPermissionHierarchy:
    """Tests for permission hierarchy logic."""
    
    def test_permission_hierarchy_order(self):
        h = Post.PERMISSION_HIERARCHY
        
        assert h['public'] < h['authenticated']
        assert h['authenticated'] < h['team']
        assert h['team'] < h['author']
    
    def test_all_permission_levels_in_hierarchy(self):
        levels = [choice[0] for choice in Post.PERMISSION_LEVELS]
        hierarchy_keys = list(Post.PERMISSION_HIERARCHY.keys())
        
        assert set(levels) == set(hierarchy_keys)


@pytest.mark.django_db
class TestPostQuerySet:
    """Tests for Post queryset behavior."""
    
    def test_posts_can_be_filtered_by_author(self, create_post, create_user):
        author1 = create_user(email='author1@test.com')
        author2 = create_user(email='author2@test.com')
        
        create_post(author=author1, title='Author 1 Post')
        create_post(author=author2, title='Author 2 Post')
        
        author1_posts = Post.objects.filter(author=author1)
        assert author1_posts.count() == 1
        assert author1_posts.first().title == 'Author 1 Post'
    
    def test_posts_can_be_filtered_by_permission_level(self, multiple_posts):
        public_posts = Post.objects.filter(read_permission='public')
        assert public_posts.count() == 3
        
        team_posts = Post.objects.filter(read_permission='team')
        assert team_posts.count() == 4
    
    def test_multiple_posts_fixture_structure(self, multiple_posts):
        assert len(multiple_posts['public']) == 3
        assert len(multiple_posts['authenticated']) == 2
        assert len(multiple_posts['team_a']) == 2
        assert len(multiple_posts['team_b']) == 2
        assert len(multiple_posts['author_only']) == 1
        
        assert 'public' in multiple_posts['authors']
        assert 'team_a' in multiple_posts['authors']