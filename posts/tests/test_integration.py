import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from posts.models import Post

User = get_user_model()


@pytest.mark.django_db
class TestPostsAPIIntegration:
    """Integration tests for complete post workflows."""

    def test_complete_post_lifecycle(self, authenticated_client, create_team):
        # Create post
        post_data = {
            'title': 'My First Post',
            'content': 'This is the content of my first post. ' * 20,
            'read_permission': 'public',
            'write_permission': 'author'
        }
        
        create_response = authenticated_client.post('/api/posts/', post_data)
        assert create_response.status_code == status.HTTP_201_CREATED
        assert create_response.data['title'] == 'My First Post'
        assert create_response.data['author']['email'] == authenticated_client.user.email
        
        post_id = create_response.data['id']
        
        # Retrieve post
        detail_url = reverse('post-detail', kwargs={'pk': post_id})
        get_response = authenticated_client.get(detail_url)
        assert get_response.status_code == status.HTTP_200_OK
        assert get_response.data['title'] == 'My First Post'
        
        # Update post
        update_data = {
            'title': 'Updated Post Title',
            'content': 'Updated content here. ' * 20,
            'read_permission': 'authenticated',
            'write_permission': 'author'
        }
        update_response = authenticated_client.put(detail_url, update_data)
        assert update_response.status_code == status.HTTP_200_OK
        assert update_response.data['title'] == 'Updated Post Title'
        assert update_response.data['read_permission'] == 'authenticated'
        
        # Delete post
        delete_response = authenticated_client.delete(detail_url)
        assert delete_response.status_code == status.HTTP_204_NO_CONTENT
        
        # Verify deletion
        verify_response = authenticated_client.get(detail_url)
        assert verify_response.status_code == status.HTTP_404_NOT_FOUND

    def test_post_visibility_across_permission_levels(self, create_user, create_team, api_client):
        team = create_team(name='Engineering')
        author = create_user(email='author@test.com', team=team)
        team_member = create_user(email='member@test.com', team=team)
        authenticated_user = create_user(email='other@test.com')
        
        # Create posts with different read permissions
        public_post = Post.objects.create(
            author=author,
            title='Public Post',
            content='Content for everyone. ' * 20,
            read_permission='public'
        )
        
        auth_post = Post.objects.create(
            author=author,
            title='Auth Post',
            content='Content for authenticated users. ' * 20,
            read_permission='authenticated'
        )
        
        team_post = Post.objects.create(
            author=author,
            title='Team Post',
            content='Content for team members. ' * 20,
            read_permission='team'
        )
        
        author_post = Post.objects.create(
            author=author,
            title='Author Post',
            content='Content for author only. ' * 20,
            read_permission='author'
        )
        
        list_url = reverse('post-list')
        
        # Anonymous user - sees only public
        response = api_client.get(list_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 1
        assert response.data['results'][0]['title'] == 'Public Post'
        
        # Authenticated user (not on team) - sees public + authenticated
        api_client.force_authenticate(user=authenticated_user)
        response = api_client.get(list_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 2
        titles = [post['title'] for post in response.data['results']]
        assert 'Public Post' in titles
        assert 'Auth Post' in titles
        
        # Team member - sees public + authenticated + team
        api_client.force_authenticate(user=team_member)
        response = api_client.get(list_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 3
        titles = [post['title'] for post in response.data['results']]
        assert 'Public Post' in titles
        assert 'Auth Post' in titles
        assert 'Team Post' in titles
        
        # Author - sees all posts
        api_client.force_authenticate(user=author)
        response = api_client.get(list_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 4

    def test_edit_permissions_hierarchy(self, create_user, create_team, api_client):
        team = create_team(name='Marketing')
        author = create_user(email='author@test.com', team=team)
        team_member = create_user(email='teammate@test.com', team=team)
        outsider = create_user(email='outsider@test.com')
        
        # Create post with team write permission
        post = Post.objects.create(
            author=author,
            title='Team Editable Post',
            content='Team members can edit this. ' * 20,
            read_permission='public',
            write_permission='team'
        )
        
        update_data = {
            'title': 'Modified Title',
            'content': 'Modified content. ' * 20,
            'read_permission': 'public',
            'write_permission': 'team'
        }
        
        detail_url = reverse('post-detail', kwargs={'pk': post.id})
        
        # Outsider cannot edit (no team access)
        api_client.force_authenticate(user=outsider)
        response = api_client.put(detail_url, update_data)
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        # Team member can edit
        api_client.force_authenticate(user=team_member)
        response = api_client.put(detail_url, update_data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Modified Title'
        
        # Author can always edit (highest in hierarchy)
        update_data['title'] = 'Author Modified'
        api_client.force_authenticate(user=author)
        response = api_client.put(detail_url, update_data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Author Modified'

    def test_superuser_bypasses_all_permissions(self, create_user, create_superuser, api_client):
        regular_user = create_user(email='user@test.com')
        superuser = create_superuser(email='admin@test.com')
        
        # Create author-only post
        private_post = Post.objects.create(
            author=regular_user,
            title='Private Post',
            content='Only author should see this. ' * 20,
            read_permission='author',
            write_permission='author'
        )
        
        detail_url = reverse('post-detail', kwargs={'pk': private_post.id})
        
        # Superuser can read
        api_client.force_authenticate(user=superuser)
        response = api_client.get(detail_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Private Post'
        
        # Superuser can edit
        update_data = {
            'title': 'Superuser Modified',
            'content': 'Modified by superuser. ' * 20,
            'read_permission': 'author',
            'write_permission': 'author'
        }
        response = api_client.put(detail_url, update_data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Superuser Modified'
        
        # Superuser can delete
        response = api_client.delete(detail_url)
        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_pagination_works_correctly(self, authenticated_client):
        # Create 25 posts
        for i in range(25):
            Post.objects.create(
                author=authenticated_client.user,
                title=f'Post {i}',
                content=f'Content for post {i}. ' * 20,
                read_permission='public'
            )
        
        list_url = reverse('post-list')
        
        # First page should have 10 posts
        response = authenticated_client.get(list_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 25
        assert len(response.data['results']) == 10
        assert response.data['next'] is not None
        assert response.data['previous'] is None
        
        # Second page
        response = authenticated_client.get(list_url, {'page': 2})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 10
        assert response.data['next'] is not None
        assert response.data['previous'] is not None
        
        # Third page (last page with 5 posts)
        response = authenticated_client.get(list_url, {'page': 3})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 5
        assert response.data['next'] is None
        assert response.data['previous'] is not None

    def test_cannot_create_post_without_authentication(self, api_client):
        post_data = {
            'title': 'Anonymous Post',
            'content': 'Trying to create without auth. ' * 20,
            'read_permission': 'public'
        }
        
        response = api_client.post('/api/posts/', post_data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_cannot_edit_others_author_only_post(self, create_user, api_client):
        author = create_user(email='author@test.com')
        other_user = create_user(email='other@test.com')
        
        post = Post.objects.create(
            author=author,
            title='Author Only Edit',
            content='Only I can edit this. ' * 20,
            read_permission='public',
            write_permission='author'
        )
        
        update_data = {
            'title': 'Hacked Title',
            'content': 'Trying to hack. ' * 20,
            'read_permission': 'public',
            'write_permission': 'author'
        }
        
        detail_url = reverse('post-detail', kwargs={'pk': post.id})
        
        # Other user cannot edit
        api_client.force_authenticate(user=other_user)
        response = api_client.put(detail_url, update_data)
        assert response.status_code == status.HTTP_404_NOT_FOUND
        
        # Verify post unchanged
        post.refresh_from_db()
        assert post.title == 'Author Only Edit'

    def test_filtering_posts_by_author(self, create_user, authenticated_client):
        author1 = create_user(email='author1@test.com')
        author2 = create_user(email='author2@test.com')
        
        # Create posts by different authors
        Post.objects.create(
            author=author1,
            title='Post by Author 1',
            content='Content 1. ' * 20,
            read_permission='public'
        )
        Post.objects.create(
            author=author1,
            title='Another by Author 1',
            content='Content 2. ' * 20,
            read_permission='public'
        )
        Post.objects.create(
            author=author2,
            title='Post by Author 2',
            content='Content 3. ' * 20,
            read_permission='public'
        )
        
        list_url = reverse('post-list')
        
        # Filter by author1
        response = authenticated_client.get(list_url, {'author': author1.id})
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 2
        for post in response.data['results']:
            assert post['author']['id'] == author1.id
        
        # Filter by author2
        response = authenticated_client.get(list_url, {'author': author2.id})
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 1
        assert response.data['results'][0]['author']['id'] == author2.id

    def test_post_excerpt_auto_generated(self, authenticated_client):
        long_content = 'This is a very long content. ' * 50 
        
        post_data = {
            'title': 'Post with Long Content',
            'content': long_content,
            'read_permission': 'public'
        }
        
        response = authenticated_client.post('/api/posts/', post_data)
        assert response.status_code == status.HTTP_201_CREATED
        
        # Excerpt should be first 200 characters
        expected_excerpt = long_content[:200]
        assert response.data['excerpt'] == expected_excerpt
        assert len(response.data['excerpt']) <= 200

        def test_default_team_users_cannot_use_team_permissions(self, create_user, api_client):
            """Test validation for team permissions on Default team users."""
            user = create_user(email='default@test.com')
            
            # User on Default team trying to create post with team read permission
            post_data = {
                'title': 'Team Post',
                'content': 'Content here. ' * 20,
                'read_permission': 'team',
                'write_permission': 'author'
            }
            
            api_client.force_authenticate(user=user)
            response = api_client.post('/api/posts/', post_data)
            
            # Should fail validation - Default team users cannot use team permissions
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert 'read_permission' in response.data or 'non_field_errors' in response.data
            
            # Try with team write permission
            post_data_write = {
                'title': 'Team Write Post',
                'content': 'Content here. ' * 20,
                'read_permission': 'public',
                'write_permission': 'team'
            }
            
            response = api_client.post('/api/posts/', post_data_write)
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert 'write_permission' in response.data or 'non_field_errors' in response.data
            
            # User on Default team CAN create posts with non-team permissions
            valid_post_data = {
                'title': 'Valid Post',
                'content': 'Content here. ' * 20,
                'read_permission': 'public',
                'write_permission': 'author'
            }
            
            response = api_client.post('/api/posts/', valid_post_data)
            assert response.status_code == status.HTTP_201_CREATED
            assert response.data['read_permission'] == 'public'
            assert response.data['write_permission'] == 'author'
            
        def test_post_ordering_by_created_date(self, authenticated_client):
            import time
            
            # Create posts with slight delays
            post1 = Post.objects.create(
                author=authenticated_client.user,
                title='First Post',
                content='Content 1. ' * 20,
                read_permission='public'
            )
            
            time.sleep(0.1)
            
            post2 = Post.objects.create(
                author=authenticated_client.user,
                title='Second Post',
                content='Content 2. ' * 20,
                read_permission='public'
            )
            
            time.sleep(0.1)
            
            post3 = Post.objects.create(
                author=authenticated_client.user,
                title='Third Post',
                content='Content 3. ' * 20,
                read_permission='public'
            )
            
            list_url = reverse('post-list')
            response = authenticated_client.get(list_url)
            
            assert response.status_code == status.HTTP_200_OK
            results = response.data['results']
            
            # Should be ordered newest first
            assert results[0]['title'] == 'Third Post'
            assert results[1]['title'] == 'Second Post'
            assert results[2]['title'] == 'First Post'

    def test_validation_errors_for_invalid_post_data(self, authenticated_client):
        """Test that proper validation errors are returned for invalid data."""
        # Missing title
        response = authenticated_client.post('/api/posts/', {
            'content': 'Content without title. ' * 20,
            'read_permission': 'public'
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'title' in response.data
        
        # Missing content
        response = authenticated_client.post('/api/posts/', {
            'title': 'Title without content',
            'read_permission': 'public'
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'content' in response.data
        
        # Invalid permission level
        response = authenticated_client.post('/api/posts/', {
            'title': 'Invalid Permission',
            'content': 'Content here. ' * 20,
            'read_permission': 'invalid_level'
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'read_permission' in response.data

    def test_post_includes_likes_and_comments_count(self, authenticated_client):
        """Test that post responses include likes_count and comments_count."""
        post_data = {
            'title': 'Post with Counts',
            'content': 'Content here. ' * 20,
            'read_permission': 'public'
        }
        
        response = authenticated_client.post('/api/posts/', post_data)
        assert response.status_code == status.HTTP_201_CREATED
        
        # Check that counts are included and initially zero
        assert 'likes_count' in response.data
        assert 'comments_count' in response.data
        assert response.data['likes_count'] == 0
        assert response.data['comments_count'] == 0

    def test_multiple_teams_isolation(self, create_user, create_team, api_client):
        """Test that team-level posts are properly isolated between teams."""
        team_a = create_team(name='Team A')
        team_b = create_team(name='Team B')
        
        user_a = create_user(email='usera@test.com', team=team_a)
        user_b = create_user(email='userb@test.com', team=team_b)
        
        # User A creates team-only post
        post_a = Post.objects.create(
            author=user_a,
            title='Team A Post',
            content='Only for Team A. ' * 20,
            read_permission='team'
        )
        
        # User B creates team-only post
        post_b = Post.objects.create(
            author=user_b,
            title='Team B Post',
            content='Only for Team B. ' * 20,
            read_permission='team'
        )
        
        list_url = reverse('post-list')
        
        # User A should only see their team's post
        api_client.force_authenticate(user=user_a)
        response = api_client.get(list_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 1
        assert response.data['results'][0]['title'] == 'Team A Post'
        
        # User B should only see their team's post
        api_client.force_authenticate(user=user_b)
        response = api_client.get(list_url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 1
        assert response.data['results'][0]['title'] == 'Team B Post'

    def test_partial_update_post(self, authenticated_client):
        """Test PATCH request for partial post updates."""
        # Create post
        post = Post.objects.create(
            author=authenticated_client.user,
            title='Original Title',
            content='Original content. ' * 20,
            read_permission='public',
            write_permission='author'
        )
        
        detail_url = reverse('post-detail', kwargs={'pk': post.id})
        
        # Update only title
        response = authenticated_client.patch(detail_url, {'title': 'Updated Title'})
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == 'Updated Title'
        
        # Verify content unchanged
        post.refresh_from_db()
        assert post.content.startswith('Original content.')


@pytest.mark.django_db
class TestPostTeamSnapshotBehavior:
    def test_post_keeps_original_team_after_author_reassignment(self, create_user, create_team, create_post):
        team_a = create_team(name='Team Snapshot A')
        team_b = create_team(name='Team Snapshot B')

        author = create_user(email='author-snapshot@test.com', team=team_a)
        post = create_post(
            author=author,
            title='Snapshot post',
            read_permission='team',
            write_permission='team',
        )

        post.refresh_from_db()
        assert post.team == team_a

        author.team = team_b
        author.save(update_fields=['team'])

        post.refresh_from_db()
        assert post.team == team_a

    def test_author_loses_access_when_moved_to_another_team(self, create_user, create_team, create_post, api_client):
        team_a = create_team(name='Team Move A')
        team_b = create_team(name='Team Move B')

        author = create_user(email='author-moved@test.com', team=team_a)
        member_same_team = create_user(email='member-a@test.com', team=team_a)

        post = create_post(
            author=author,
            title='Team-bound post',
            read_permission='team',
            write_permission='team',
        )

        list_url = reverse('post-list')
        detail_url = reverse('post-detail', kwargs={'pk': post.id})

        api_client.force_authenticate(user=author)
        response = api_client.get(detail_url)
        assert response.status_code == status.HTTP_200_OK

        author.team = team_b
        author.save(update_fields=['team'])

        api_client.force_authenticate(user=author)
        response = api_client.get(detail_url)
        assert response.status_code == status.HTTP_404_NOT_FOUND

        response = api_client.get(list_url)
        visible_ids = [item['id'] for item in response.data['results']]
        assert post.id not in visible_ids

        api_client.force_authenticate(user=member_same_team)
        response = api_client.get(detail_url)
        assert response.status_code == status.HTTP_200_OK
