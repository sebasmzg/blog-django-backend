import pytest
from django.urls import reverse
from rest_framework import status
from posts.models import Post


@pytest.mark.django_db
class TestPostListView:
    """Tests for GET /api/posts/ - List posts."""
    
    def test_anonymous_user_sees_only_public_posts(self, api_client, create_user, create_post):
        author = create_user(email='author@test.com')
        
        # Create posts with different read permissions
        public_post = create_post(author=author, title='Public Post', read_permission='public')
        auth_post = create_post(author=author, title='Auth Post', read_permission='authenticated')
        team_post = create_post(author=author, title='Team Post', read_permission='team')
        author_post = create_post(author=author, title='Author Post', read_permission='author')
        
        url = reverse('post-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['title'] == 'Public Post'
    
    def test_authenticated_user_sees_public_and_authenticated_posts(self, authenticated_client, create_user, create_post):
        author = create_user(email='author@test.com')
        
        public_post = create_post(author=author, title='Public Post', read_permission='public')
        auth_post = create_post(author=author, title='Auth Post', read_permission='authenticated')
        team_post = create_post(author=author, title='Team Post', read_permission='team')
        author_post = create_post(author=author, title='Author Post', read_permission='author')
        
        url = reverse('post-list')
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 2
        titles = [post['title'] for post in response.data['results']]
        assert 'Public Post' in titles
        assert 'Auth Post' in titles
        assert 'Team Post' not in titles
        assert 'Author Post' not in titles
    
    def test_team_member_sees_public_authenticated_and_team_posts(self, create_user, create_team, create_post, api_client):
        team = create_team(name='Engineering')
        author = create_user(email='author@test.com', team=team)
        team_member = create_user(email='member@test.com', team=team)
        
        public_post = create_post(author=author, title='Public Post', read_permission='public')
        auth_post = create_post(author=author, title='Auth Post', read_permission='authenticated')
        team_post = create_post(author=author, title='Team Post', read_permission='team')
        author_post = create_post(author=author, title='Author Post', read_permission='author')
        
        api_client.force_authenticate(user=team_member)
        url = reverse('post-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 3
        titles = [post['title'] for post in response.data['results']]
        assert 'Public Post' in titles
        assert 'Auth Post' in titles
        assert 'Team Post' in titles
        assert 'Author Post' not in titles
        
    def test_team_member_cannot_see_author_only_post_from_same_team(self, create_user, create_team, create_post, api_client):
        team = create_team(name='Engineering')
        author = create_user(email='author@test.com', team=team)
        team_member = create_user(email='member@test.com', team=team)
        
        author_only_post = create_post(
            author=author, 
            title='Author Only Post', 
            read_permission='author'
        )
        
        api_client.force_authenticate(user=team_member)
        url = reverse('post-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        assert len(response.data['results']) == 0
        
        url = reverse('post-detail', kwargs={'pk': author_only_post.id})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        api_client.force_authenticate(user=author)
        url = reverse('post-list')
        response = api_client.get(url)
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['title'] == 'Author Only Post'
        
    def test_author_sees_all_their_posts(self, create_user, create_post, create_team, api_client):
        team = create_team(name='Authors Team')
        author = create_user(email='author@test.com', team=team)
        
        public_post = create_post(author=author, title='Public Post', read_permission='public')
        auth_post = create_post(author=author, title='Auth Post', read_permission='authenticated')
        team_post = create_post(author=author, title='Team Post', read_permission='team')
        author_post = create_post(author=author, title='Author Post', read_permission='author')
        
        api_client.force_authenticate(user=author)
        url = reverse('post-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 4
        titles = [post['title'] for post in response.data['results']]
        assert 'Public Post' in titles
        assert 'Auth Post' in titles
        assert 'Team Post' in titles
        assert 'Author Post' in titles
    
    def test_pagination_works_10_posts_per_page(self, api_client, create_user, create_post):
        author = create_user(email='author@test.com')
        
        # Create 25 public posts
        for i in range(25):
            create_post(author=author, title=f'Post {i}', read_permission='public')
        
        url = reverse('post-list')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 10
        assert response.data['count'] == 25
        assert response.data['next'] is not None
        assert response.data['previous'] is None
        
        # Get page 2
        response = api_client.get(response.data['next'])
        assert len(response.data['results']) == 10
        
        # Get page 3
        response = api_client.get(response.data['next'])
        assert len(response.data['results']) == 5
        assert response.data['next'] is None
    
    def test_empty_list_if_no_accessible_posts(self, authenticated_client, create_user, create_post):
        author = create_user(email='author@test.com')
        
        # Create only author-only posts
        create_post(author=author, title='Author Post 1', read_permission='author')
        create_post(author=author, title='Author Post 2', read_permission='author')
        
        url = reverse('post-list')
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 0
        assert response.data['count'] == 0
    
    def test_superuser_sees_all_posts(self, superuser_client, create_user, create_post):
        author = create_user(email='author@test.com')
        
        public_post = create_post(author=author, title='Public Post', read_permission='public')
        auth_post = create_post(author=author, title='Auth Post', read_permission='authenticated')
        team_post = create_post(author=author, title='Team Post', read_permission='team')
        author_post = create_post(author=author, title='Author Post', read_permission='author')
        
        url = reverse('post-list')
        response = superuser_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 4


@pytest.mark.django_db
class TestPostCreateView:
    """Tests for POST /api/posts/ - Create post."""
    
    def test_authenticated_user_can_create_post(self, authenticated_client):
        url = reverse('post-list')
        data = {
            'title': 'New Post',
            'content': 'This is the content of the new post.',
            'read_permission': 'public',
            'write_permission': 'author'
        }
        
        response = authenticated_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['title'] == 'New Post'
        assert response.data['content'] == 'This is the content of the new post.'
        assert response.data['author']['email'] == authenticated_client.user.email
        assert Post.objects.count() == 1
    
    def test_anonymous_user_cannot_create_post(self, api_client):
        url = reverse('post-list')
        data = {
            'title': 'New Post',
            'content': 'Content',
            'read_permission': 'public',
            'write_permission': 'author'
        }
        
        response = api_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert Post.objects.count() == 0
    
    def test_author_auto_set_to_request_user(self, authenticated_client, create_user):
        url = reverse('post-list')
        other_user = create_user(email='other@test.com')
        
        data = {
            'title': 'My Post',
            'content': 'My content',
            'author': other_user.id  
        }
        
        response = authenticated_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['author']['email'] == authenticated_client.user.email
        assert response.data['author']['email'] != other_user.email
    
    def test_excerpt_auto_generates_on_create(self, authenticated_client):
        url = reverse('post-list')
        content = 'This is a long content that should be used to generate the excerpt automatically.'
        
        data = {
            'title': 'Test Post',
            'content': content
        }
        
        response = authenticated_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['excerpt'] == content
        assert 'excerpt' not in data  # We didn't send it
    
    def test_create_with_team_permission_requires_valid_team(self, authenticated_client, create_team):
        from users.models import Team
        default_team = Team.objects.get(name='Default')
        
        # authenticated_client.user is on Default Team
        assert authenticated_client.user.team == default_team
        
        url = reverse('post-list')
        data = {
            'title': 'Team Post',
            'content': 'Team content',
            'read_permission': 'team'
        }
        
        response = authenticated_client.post(url, data, format='json')
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'read_permission' in response.data


@pytest.mark.django_db
class TestPostRetrieveView:
    """Tests for GET /api/posts/<id>/ - Retrieve post detail."""
    
    def test_returns_404_if_no_read_access(self, authenticated_client, create_user, create_post):
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Author Only', read_permission='author')
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        response = authenticated_client.get(url)
        
        # Should return 404, not 403 (security through obscurity)
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_returns_post_if_user_has_read_access(self, authenticated_client, create_user, create_post):
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Public Post', read_permission='public')
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Public Post'
        assert response.data['id'] == post.id
    
    def test_superuser_can_retrieve_any_post(self, superuser_client, create_user, create_post):
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Author Only', read_permission='author')
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        response = superuser_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Author Only'
    
    def test_team_member_can_retrieve_team_post(self, create_user, create_team, create_post, api_client):
        team = create_team(name='Engineering')
        author = create_user(email='author@test.com', team=team)
        team_member = create_user(email='member@test.com', team=team)
        
        post = create_post(author=author, title='Team Post', read_permission='team')
        
        api_client.force_authenticate(user=team_member)
        url = reverse('post-detail', kwargs={'pk': post.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Team Post'


@pytest.mark.django_db
class TestPostUpdateView:
    """Tests for PUT/PATCH /api/posts/<id>/ - Update post."""
    
    def test_returns_404_if_no_write_access(self, authenticated_client, create_user, create_post):
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Author Only', write_permission='author')
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        data = {'title': 'Updated Title'}
        
        response = authenticated_client.patch(url, data, format='json')
        
        # Should return 404, not 403 (security through obscurity)
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_user_can_edit_if_has_write_permission(self, create_user, create_team, create_post, api_client):
        team = create_team(name='DevOps')
        author = create_user(email='author@test.com', team=team)
        team_member = create_user(email='member@test.com', team=team)
        
        post = create_post(
            author=author,
            title='Original Title',
            content='Original content',
            write_permission='team'
        )
        
        api_client.force_authenticate(user=team_member)
        url = reverse('post-detail', kwargs={'pk': post.id})
        data = {
            'title': 'Updated by Team Member',
            'content': 'Updated content'
        }
        
        response = api_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Updated by Team Member'
        assert response.data['content'] == 'Updated content'
        
        post.refresh_from_db()
        assert post.title == 'Updated by Team Member'
    
    def test_superuser_can_edit_any_post(self, superuser_client, create_user, create_post):
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Author Only', write_permission='author')
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        data = {'title': 'Edited by Admin'}
        
        response = superuser_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Edited by Admin'
    
    def test_excerpt_regenerates_on_content_change(self, authenticated_client, create_post):
        post = create_post(
            author=authenticated_client.user,
            content='Original content',
            write_permission='author'
        )
        
        original_excerpt = post.excerpt
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        data = {'content': 'New content that is completely different'}
        
        response = authenticated_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['excerpt'] == 'New content that is completely different'
        assert response.data['excerpt'] != original_excerpt
        
        post.refresh_from_db()
        assert post.excerpt == 'New content that is completely different'
    
    def test_author_cannot_be_changed_on_update(self, authenticated_client, create_user, create_post):
        other_user = create_user(email='other@test.com')
        post = create_post(
            author=authenticated_client.user,
            title='My Post',
            write_permission='author'
        )
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        data = {
            'title': 'Updated Title',
            'author': other_user.id  
        }
        
        response = authenticated_client.patch(url, data, format='json')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['author']['email'] == authenticated_client.user.email
        assert response.data['author']['email'] != other_user.email
        
        post.refresh_from_db()
        assert post.author == authenticated_client.user


@pytest.mark.django_db
class TestPostDeleteView:
    """Tests for DELETE /api/posts/<id>/ - Delete post."""
    
    def test_returns_404_if_no_write_access(self, authenticated_client, create_user, create_post):
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Author Only', write_permission='author')
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert Post.objects.filter(id=post.id).exists()
    
    def test_user_can_delete_if_has_write_permission(self, authenticated_client, create_post):
        post = create_post(
            author=authenticated_client.user,
            title='My Post',
            write_permission='author'
        )
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Post.objects.filter(id=post.id).exists()
    
    def test_superuser_can_delete_any_post(self, superuser_client, create_user, create_post):
        author = create_user(email='author@test.com')
        post = create_post(author=author, title='Author Only', write_permission='author')
        
        url = reverse('post-detail', kwargs={'pk': post.id})
        response = superuser_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Post.objects.filter(id=post.id).exists()
    
    def test_team_member_can_delete_team_post(self, create_user, create_team, create_post, api_client):
        team = create_team(name='Marketing')
        author = create_user(email='author@test.com', team=team)
        team_member = create_user(email='member@test.com', team=team)
        
        post = create_post(
            author=author,
            title='Team Post',
            write_permission='team'
        )
        
        api_client.force_authenticate(user=team_member)
        url = reverse('post-detail', kwargs={'pk': post.id})
        response = api_client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Post.objects.filter(id=post.id).exists()


@pytest.mark.django_db
class TestPostFiltering:
    """Tests for filtering posts by author."""
    
    def test_filter_posts_by_author(self, api_client, create_user, create_post):
        author1 = create_user(email='author1@test.com')
        author2 = create_user(email='author2@test.com')
        
        post1 = create_post(author=author1, title='Author 1 Post', read_permission='public')
        post2 = create_post(author=author2, title='Author 2 Post', read_permission='public')
        post3 = create_post(author=author1, title='Another Author 1 Post', read_permission='public')
        
        url = reverse('post-list')
        response = api_client.get(url, {'author': author1.id})
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 2
        titles = [post['title'] for post in response.data['results']]
        assert 'Author 1 Post' in titles
        assert 'Another Author 1 Post' in titles
        assert 'Author 2 Post' not in titles
    
    def test_filter_respects_permissions(self, api_client, create_user, create_post):
        """Test that filtering still respects read permissions."""
        author = create_user(email='author@test.com')
        
        public_post = create_post(author=author, title='Public', read_permission='public')
        private_post = create_post(author=author, title='Private', read_permission='author')
        
        url = reverse('post-list')
        response = api_client.get(url, {'author': author.id})
        
        assert response.status_code == status.HTTP_200_OK
        # Anonymous user should only see public post
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['title'] == 'Public'
