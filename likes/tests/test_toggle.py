import pytest
from rest_framework import status
from likes.models import Like
from posts.models import Post


@pytest.mark.django_db
class TestLikeToggle:
    """Test suite for like/unlike toggle functionality"""
    
    def test_authenticated_user_can_like_post(self, authenticated_client, create_post):
        post = create_post(
            title="Test Post",
            content="Content",
            author=authenticated_client.user,
            read_permission='public'
        )
        
        url = f'/api/posts/{post.id}/like/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['message'] == 'Post liked successfully'
        assert Like.objects.filter(user=authenticated_client.user, post=post).exists()
        
        post.refresh_from_db()
        assert post.likes_count == 1
    
    def test_authenticated_user_can_unlike_post(self, authenticated_client, create_post):
        post = create_post(
            title="Test Post",
            content="Content",
            author=authenticated_client.user,
            read_permission='public'
        )
        
        Like.objects.create(user=authenticated_client.user, post=post)
        post.refresh_from_db()
        initial_count = post.likes_count
        
        url = f'/api/posts/{post.id}/like/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['message'] == 'Post unliked successfully'
        assert not Like.objects.filter(user=authenticated_client.user, post=post).exists()
        
        post.refresh_from_db()
        assert post.likes_count == initial_count - 1
    
    def test_liking_same_post_twice_toggles_unlike(self, authenticated_client, create_post):
        post = create_post(
            title="Test Post",
            content="Content",
            author=authenticated_client.user,
            read_permission='public'
        )
        
        url = f'/api/posts/{post.id}/like/'
        
        response1 = authenticated_client.post(url)
        assert response1.status_code == status.HTTP_201_CREATED
        assert Like.objects.filter(user=authenticated_client.user, post=post).exists()
        
        response2 = authenticated_client.post(url)
        assert response2.status_code == status.HTTP_200_OK
        assert not Like.objects.filter(user=authenticated_client.user, post=post).exists()
        
        response3 = authenticated_client.post(url)
        assert response3.status_code == status.HTTP_201_CREATED
        assert Like.objects.filter(user=authenticated_client.user, post=post).exists()
    
    def test_anonymous_user_cannot_like(self, api_client, create_post, create_user):
        author = create_user(email="author@test.com")
        post = create_post(
            title="Public Post",
            content="Content",
            author=author,
            read_permission='public'
        )
        
        url = f'/api/posts/{post.id}/like/'
        response = api_client.post(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert Like.objects.count() == 0
    
    def test_user_cannot_like_post_without_read_permission(
        self, authenticated_client, create_user, create_team, create_post
    ):
        team_a = create_team(name="Team A")
        team_b = create_team(name="Team B")
        
        author = create_user(email="author@test.com", team=team_a)
        authenticated_client.user.team = team_b
        authenticated_client.user.save()
        
        post = create_post(
            title="Team Only Post",
            content="Secret content",
            author=author,
            read_permission='team'
        )
        
        url = f'/api/posts/{post.id}/like/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert Like.objects.count() == 0
    
    def test_user_with_read_permission_can_like(
        self, authenticated_client, create_user, create_team, create_post
    ):
        team = create_team(name="Engineering")
        
        author = create_user(email="author@test.com", team=team)
        authenticated_client.user.team = team
        authenticated_client.user.save()
        
        post = create_post(
            title="Team Post",
            content="Content",
            author=author,
            read_permission='team'
        )
        
        url = f'/api/posts/{post.id}/like/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Like.objects.filter(user=authenticated_client.user, post=post).exists()
    
    def test_superuser_can_like_any_post(self, superuser_client, create_user, create_post):
        author = create_user(email="author@test.com")
        
        post = create_post(
            title="Private Post",
            content="Secret",
            author=author,
            read_permission='author'
        )
        
        url = f'/api/posts/{post.id}/like/'
        response = superuser_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Like.objects.filter(user=superuser_client.user, post=post).exists()
    
    def test_user_can_like_public_post(self, authenticated_client, create_user, create_post):
        author = create_user(email="author@test.com")
        
        post = create_post(
            title="Public Post",
            content="Everyone can see this",
            author=author,
            read_permission='public'
        )
        
        url = f'/api/posts/{post.id}/like/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Like.objects.filter(user=authenticated_client.user, post=post).exists()
    
    def test_user_can_like_authenticated_post(
        self, authenticated_client, create_user, create_post
    ):
        author = create_user(email="author@test.com")
        
        post = create_post(
            title="Authenticated Post",
            content="Only logged-in users",
            author=author,
            read_permission='authenticated'
        )
        
        url = f'/api/posts/{post.id}/like/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Like.objects.filter(user=authenticated_client.user, post=post).exists()
    
    def test_author_can_like_own_post(self, authenticated_client, create_post):
        post = create_post(
            title="My Post",
            content="I wrote this",
            author=authenticated_client.user,
            read_permission='public'
        )
        
        url = f'/api/posts/{post.id}/like/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Like.objects.filter(user=authenticated_client.user, post=post).exists()
    
    def test_like_nonexistent_post_returns_404(self, authenticated_client):
        url = '/api/posts/99999/like/'
        response = authenticated_client.post(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_toggle_response_includes_liked_status(
        self, authenticated_client, create_post
    ):
        post = create_post(
            title="Test Post",
            content="Content",
            author=authenticated_client.user,
            read_permission='public'
        )
        
        url = f'/api/posts/{post.id}/like/'
        
        response = authenticated_client.post(url)
        assert response.data['liked'] is True
        
        response = authenticated_client.post(url)
        assert response.data['liked'] is False
    
    def test_toggle_response_includes_likes_count(
        self, authenticated_client, create_user, create_post
    ):
        post = create_post(
            title="Popular Post",
            content="Content",
            author=authenticated_client.user,
            read_permission='public'
        )
        
        user1 = create_user(email="user1@test.com")
        user2 = create_user(email="user2@test.com")
        Like.objects.create(user=user1, post=post)
        Like.objects.create(user=user2, post=post)
        
        url = f'/api/posts/{post.id}/like/'
        
        response = authenticated_client.post(url)
        assert response.data['likes_count'] == 3
        
        response = authenticated_client.post(url)
        assert response.data['likes_count'] == 2