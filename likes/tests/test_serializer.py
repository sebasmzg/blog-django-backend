import pytest
from likes.serializers import LikeSerializer
from likes.models import Like


@pytest.mark.django_db
class TestLikeSerializer:
    """Test suite for LikeSerializer"""
    
    def test_serializer_includes_user_and_post(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        like = Like.objects.create(user=liker, post=post)
        serializer = LikeSerializer(like)
        
        data = serializer.data
        
        assert 'id' in data
        assert 'user' in data
        assert 'post' in data
        assert 'created_at' in data
    
    def test_serializer_includes_created_at(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        like = Like.objects.create(user=liker, post=post)
        serializer = LikeSerializer(like)
        
        data = serializer.data
        
        assert 'created_at' in data
        assert data['created_at'] is not None
        assert 'T' in data['created_at']  
    
    def test_nested_username_serialization(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        like = Like.objects.create(user=liker, post=post)
        serializer = LikeSerializer(like)
        
        data = serializer.data
        
        assert 'user' in data
        assert isinstance(data['user'], dict)
        assert 'id' in data['user']
        assert 'email' in data['user']
        assert data['user']['email'] == "liker@test.com"
    
    def test_nested_post_title_serialization(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Amazing Blog Post", author=author)
        liker = create_user(email="liker@test.com")
        
        like = Like.objects.create(user=liker, post=post)
        serializer = LikeSerializer(like)
        
        data = serializer.data
        
        assert 'post' in data
        assert isinstance(data['post'], dict)
        assert 'id' in data['post']
        assert 'title' in data['post']
        assert data['post']['title'] == "Amazing Blog Post"
    
    def test_serializer_read_only_fields(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        like = Like.objects.create(user=liker, post=post)
        
        serializer = LikeSerializer(
            like,
            data={
                'id': 9999,
                'created_at': '2020-01-01T00:00:00Z'
            },
            partial=True
        )
        
        assert serializer.is_valid()
        
        updated_like = serializer.save()
        assert updated_like.id == like.id
        assert updated_like.created_at == like.created_at
    
    def test_serializer_list_response_format(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Popular Post", author=author)
        
        liker1 = create_user(email="liker1@test.com")
        liker2 = create_user(email="liker2@test.com")
        liker3 = create_user(email="liker3@test.com")
        
        Like.objects.create(user=liker1, post=post)
        Like.objects.create(user=liker2, post=post)
        Like.objects.create(user=liker3, post=post)
        
        likes = Like.objects.filter(post=post)
        serializer = LikeSerializer(likes, many=True)
        
        data = serializer.data
        
        assert len(data) == 3
        
        for like_data in data:
            assert 'id' in like_data
            assert 'user' in like_data
            assert 'post' in like_data
            assert 'created_at' in like_data
            assert isinstance(like_data['user'], dict)
            assert isinstance(like_data['post'], dict)
    
    def test_nested_user_includes_only_safe_fields(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        like = Like.objects.create(user=liker, post=post)
        serializer = LikeSerializer(like)
        
        data = serializer.data
        
        assert 'password' not in data['user']
        
        assert 'id' in data['user']
        assert 'email' in data['user']
        assert 'first_name' in data['user']
        assert 'last_name' in data['user']
        assert 'team' in data['user']
        assert 'date_joined' in data['user']
        assert 'is_superuser' in data['user']
        assert 'is_staff' in data['user']
    
    def test_nested_post_includes_essential_fields(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(
            title="Long Blog Post",
            content="This is a very long content " * 100,
            author=author
        )
        liker = create_user(email="liker@test.com")
        
        like = Like.objects.create(user=liker, post=post)
        serializer = LikeSerializer(like)
        
        data = serializer.data
        
        assert 'id' in data['post']
        assert 'title' in data['post']

        assert data['post']['title'] == "Long Blog Post"
    
    def test_serializer_validates_user_post_combination(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        Like.objects.create(user=liker, post=post)
        
        serializer = LikeSerializer(data={
            'user_id': liker.id,
            'post_id': post.id
        })
        
        assert not serializer.is_valid()
        assert 'non_field_errors' in serializer.errors or 'unique_together' in str(serializer.errors)
        
    def test_serializer_create_with_valid_data(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        serializer = LikeSerializer(data={
            'user_id': liker.id,
            'post_id': post.id
        })
        
        assert serializer.is_valid(), serializer.errors
        like = serializer.save()
        
        assert like.user == liker
        assert like.post == post
        assert Like.objects.filter(user=liker, post=post).exists()
    
    def test_serializer_requires_post_id(self, create_user):
        liker = create_user(email="liker@test.com")
        
        serializer = LikeSerializer(data={
            'user_id': liker.id
        })
        
        assert not serializer.is_valid()
        assert 'post_id' in serializer.errors
    
    def test_serializer_with_invalid_user_id(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        
        serializer = LikeSerializer(data={
            'user_id': 99999,  
            'post_id': post.id
        })
        
        assert not serializer.is_valid()
        assert 'user_id' in serializer.errors
    
    def test_serializer_with_invalid_post_id(self, create_user):
        liker = create_user(email="liker@test.com")
        
        serializer = LikeSerializer(data={
            'user_id': liker.id,
            'post_id': 99999  
        })
        
        assert not serializer.is_valid()
        assert 'post_id' in serializer.errors
    
    def test_serializer_doesnt_expose_user_id_in_response(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        like = Like.objects.create(user=liker, post=post)
        serializer = LikeSerializer(like)
        
        data = serializer.data
        
        assert 'user_id' not in data
        assert 'post_id' not in data
        
        assert 'user' in data
        assert 'post' in data
    
    def test_serializer_validation_error_message(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        liker = create_user(email="liker@test.com")
        
        Like.objects.create(user=liker, post=post)
        
        serializer = LikeSerializer(data={
            'user_id': liker.id,
            'post_id': post.id
        })
        
        assert not serializer.is_valid()
        
        error_message = str(serializer.errors).lower()
        assert 'already' in error_message or 'duplicate' in error_message or 'unique' in error_message
    
    def test_serializer_ordering_in_list(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(title="Test Post", author=author)
        
        liker1 = create_user(email="liker1@test.com")
        liker2 = create_user(email="liker2@test.com")
        liker3 = create_user(email="liker3@test.com")
        
        like1 = Like.objects.create(user=liker1, post=post)
        like2 = Like.objects.create(user=liker2, post=post)
        like3 = Like.objects.create(user=liker3, post=post)
        
        likes = Like.objects.filter(post=post)
        serializer = LikeSerializer(likes, many=True)
        
        data = serializer.data
        
        assert data[0]['id'] == like3.id
        assert data[1]['id'] == like2.id
        assert data[2]['id'] == like1.id