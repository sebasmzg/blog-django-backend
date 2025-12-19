import pytest
from django.urls import reverse
from rest_framework import status

@pytest.mark.django_db
class TestCommentAPI:
    """Test Comment API endpoints."""
    
    def test_create_comment_authenticated_user(self, authenticated_client, create_post):
        author = authenticated_client.user
        post = create_post(
            author=author,
            title='Test Post',
            content='Content',
            read_permission='public'
        )
        
        url = reverse('comment-list')
        data = {
            'post': post.id,
            'content': 'Great post!'
        }
        
        response = authenticated_client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['content'] == 'Great post!'
        assert response.data['user_email'] == author.email
    
    def test_create_comment_unauthenticated_user(self, api_client, create_user, create_post):
        author = create_user(email='author@test.com')
        post = create_post(
            author=author,
            read_permission='public'
        )
        
        url = reverse('comment-list')
        data = {
            'post': post.id,
            'content': 'Comment'
        }
        
        response = api_client.post(url, data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_create_comment_without_view_access(self, authenticated_client, create_user, create_team, create_post):
        team_a = create_team(name='Team A')
        team_b = create_team(name='Team B')
        
        author = create_user(email='author@test.com', team=team_a)
        commenter = create_user(email='commenter@test.com', team=team_b)
        
        post = create_post(
            author=author,
            read_permission='team'  
        )
        
        authenticated_client.force_authenticate(user=commenter)
        
        url = reverse('comment-list')
        data = {
            'post': post.id,
            'content': 'Comment'
        }
        
        response = authenticated_client.post(url, data)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_list_comments_for_post(self, authenticated_client, create_user, create_post):
        from comments.models import Comment
        
        author = authenticated_client.user
        post = create_post(author=author, read_permission='public')
        
        user2 = create_user(email='user2@test.com')
        
        Comment.objects.create(user=author, post=post, content='Comment 1')
        Comment.objects.create(user=user2, post=post, content='Comment 2')
        Comment.objects.create(user=author, post=post, content='Comment 3')
        
        url = reverse('comment-list')
        response = authenticated_client.get(url, {'post': post.id})
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['comments_count'] == 3
        assert len(response.data['results']) == 3
    
    def test_list_comments_pagination(self, authenticated_client, create_post):
        from comments.models import Comment
        
        author = authenticated_client.user
        post = create_post(author=author, read_permission='public')
        
        for i in range(25):
            Comment.objects.create(
                user=author,
                post=post,
                content=f'Comment {i+1}'
            )
        
        url = reverse('comment-list')
        response = authenticated_client.get(url, {'post': post.id})
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 25
        assert len(response.data['results']) == 10  
        assert response.data['next'] is not None
        assert response.data['previous'] is None
    
    def test_filter_comments_by_user(self, authenticated_client, create_user, create_post):
        from comments.models import Comment
        
        author = authenticated_client.user
        user2 = create_user(email='user2@test.com')
        post = create_post(author=author, read_permission='public')
        
        Comment.objects.create(user=author, post=post, content='My comment 1')
        Comment.objects.create(user=user2, post=post, content='Other comment')
        Comment.objects.create(user=author, post=post, content='My comment 2')
        
        url = reverse('comment-list')
        response = authenticated_client.get(url, {'user': author.id})
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['comments_count'] == 2
    
    def test_delete_own_comment(self, authenticated_client, create_post):
        from comments.models import Comment
        
        author = authenticated_client.user
        post = create_post(author=author, read_permission='public')
        comment = Comment.objects.create(user=author, post=post, content='My comment')
        
        url = reverse('comment-detail', kwargs={'pk': comment.id})
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Comment.objects.filter(id=comment.id).exists()
    
    def test_cannot_delete_other_user_comment(self, authenticated_client, create_user, create_post):
        from comments.models import Comment
        
        author = create_user(email='author@test.com')
        commenter = create_user(email='commenter@test.com')
        post = create_post(author=author, read_permission='public')
        comment = Comment.objects.create(user=commenter, post=post, content='Comment')
        
        authenticated_client.force_authenticate(user=author)
        
        url = reverse('comment-detail', kwargs={'pk': comment.id})
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert Comment.objects.filter(id=comment.id).exists()
    
    def test_superuser_can_delete_any_comment(self, superuser_client, create_user, create_post):
        from comments.models import Comment
        
        author = create_user(email='author@test.com')
        post = create_post(author=author, read_permission='public')
        comment = Comment.objects.create(user=author, post=post, content='Comment')
        
        url = reverse('comment-detail', kwargs={'pk': comment.id})
        response = superuser_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Comment.objects.filter(id=comment.id).exists()
    
    def test_comment_includes_user_info(self, authenticated_client, create_post):
        from comments.models import Comment
        
        author = authenticated_client.user
        post = create_post(author=author, read_permission='public')
        comment = Comment.objects.create(user=author, post=post, content='Test')
        
        url = reverse('comment-detail', kwargs={'pk': comment.id})
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'created_at' in response.data
        assert response.data['user_email'] == author.email
        
    def test_public_user_can_view_public_post_comments(self, api_client, create_post, create_user):
        user = create_user("testuser@example.com")
        post = create_post(read_permission="public", author=user)
        url = reverse("post-comments", kwargs={"post_id": post.id})
        response = api_client.get(url)

        assert response.status_code == 200
        
    def test_public_user_cannot_view_private_post_comments(self, api_client, create_post, create_user):
        user = create_user("testuser@example.com")
        post = create_post(read_permission="authenticated", author=user)
        url = reverse("post-comments", kwargs={"post_id": post.id})
        response = api_client.get(url)

        assert response.status_code == 404

