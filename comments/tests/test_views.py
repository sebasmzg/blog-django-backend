import pytest
from django.urls import reverse
from rest_framework import status
from comments.models import Comment


@pytest.mark.django_db
class TestPostCommentCreateAPI:
    """Test POST /api/posts/{post_id}/comments/ endpoint."""

    def test_create_comment_authenticated_user(self, authenticated_client, create_post):
        author = authenticated_client.user
        post = create_post(
            author=author,
            title="Test Post",
            content="Content",
            read_permission="public",
        )

        url = reverse("post-comments", kwargs={"post_id": post.id})
        data = {"content": "Great post!"}

        response = authenticated_client.post(url, data)

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["content"] == "Great post!"
        assert response.data["user"]["email"] == author.email

    def test_create_comment_unauthenticated_user(
        self, api_client, create_user, create_post
    ):
        author = create_user(email="author@test.com")
        post = create_post(author=author, read_permission="public")

        url = reverse("post-comments", kwargs={"post_id": post.id})
        data = {"content": "Comment"}

        response = api_client.post(url, data)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_create_comment_without_view_access(
        self, authenticated_client, create_user, create_team, create_post
    ):
        team_a = create_team(name="Team A")
        team_b = create_team(name="Team B")

        author = create_user(email="author@test.com", team=team_a)
        commenter = create_user(email="commenter@test.com", team=team_b)

        post = create_post(author=author, read_permission="team")

        authenticated_client.force_authenticate(user=commenter)

        url = reverse("post-comments", kwargs={"post_id": post.id})
        data = {"content": "Comment"}

        response = authenticated_client.post(url, data)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_create_comment_on_nonexistent_post(self, authenticated_client):
        url = reverse("post-comments", kwargs={"post_id": 99999})
        data = {"content": "Comment"}

        response = authenticated_client.post(url, data)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_create_comment_increments_comments_count(
        self, authenticated_client, create_post
    ):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")

        assert post.comments_count == 0

        url = reverse("post-comments", kwargs={"post_id": post.id})
        authenticated_client.post(url, {"content": "First comment"})
        authenticated_client.post(url, {"content": "Second comment"})

        post.refresh_from_db()
        assert post.comments_count == 2


@pytest.mark.django_db
class TestPostCommentListAPI:
    """Test GET /api/posts/{post_id}/comments/ endpoint."""

    def test_list_comments_for_post(
        self, authenticated_client, create_user, create_post
    ):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")

        user2 = create_user(email="user2@test.com")

        Comment.objects.create(user=author, post=post, content="Comment 1")
        Comment.objects.create(user=user2, post=post, content="Comment 2")
        Comment.objects.create(user=author, post=post, content="Comment 3")

        url = reverse("post-comments", kwargs={"post_id": post.id})
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data["comments_count"] == 3
        assert len(response.data["results"]) == 3

    def test_list_comments_pagination(self, authenticated_client, create_post):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")

        for i in range(25):
            Comment.objects.create(
                user=author, post=post, content=f"Comment {i + 1}"
            )

        url = reverse("post-comments", kwargs={"post_id": post.id})
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 25
        assert len(response.data["results"]) == 10
        assert response.data["next"] is not None
        assert response.data["previous"] is None

    def test_list_comments_only_returns_comments_for_given_post(
        self, authenticated_client, create_user, create_post
    ):
        author = authenticated_client.user
        post_a = create_post(author=author, read_permission="public", title="Post A")
        post_b = create_post(author=author, read_permission="public", title="Post B")

        Comment.objects.create(user=author, post=post_a, content="Comment on A")
        Comment.objects.create(user=author, post=post_b, content="Comment on B")
        Comment.objects.create(user=author, post=post_a, content="Another on A")

        url = reverse("post-comments", kwargs={"post_id": post_a.id})
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data["comments_count"] == 2
        contents = [r["content"] for r in response.data["results"]]
        assert "Comment on A" in contents
        assert "Another on A" in contents
        assert "Comment on B" not in contents

    def test_public_user_can_view_public_post_comments(
        self, api_client, create_post, create_user
    ):
        user = create_user("testuser@example.com")
        post = create_post(read_permission="public", author=user)
        url = reverse("post-comments", kwargs={"post_id": post.id})
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK

    def test_public_user_cannot_view_private_post_comments(
        self, api_client, create_post, create_user
    ):
        user = create_user("testuser@example.com")
        post = create_post(read_permission="authenticated", author=user)
        url = reverse("post-comments", kwargs={"post_id": post.id})
        response = api_client.get(url)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_comment_includes_user_info(self, authenticated_client, create_post):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")
        Comment.objects.create(user=author, post=post, content="Test")

        url = reverse("post-comments", kwargs={"post_id": post.id})
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        comment_data = response.data["results"][0]
        assert "created_at" in comment_data
        assert comment_data["user"]["email"] == author.email

    def test_list_comments_nonexistent_post(self, authenticated_client):
        url = reverse("post-comments", kwargs={"post_id": 99999})
        response = authenticated_client.get(url)

        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestPostCommentDeleteAPI:
    """Test DELETE /api/posts/{post_id}/comments/{comment_id}/ endpoint."""

    def test_delete_own_comment(self, authenticated_client, create_post):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")
        comment = Comment.objects.create(user=author, post=post, content="My comment")

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post.id, "comment_id": comment.id},
        )
        response = authenticated_client.delete(url)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Comment.objects.filter(id=comment.id).exists()

    def test_cannot_delete_other_user_comment(
        self, authenticated_client, create_user, create_post
    ):
        author = create_user(email="author@test.com")
        commenter = create_user(email="commenter@test.com")
        post = create_post(author=author, read_permission="public")
        comment = Comment.objects.create(
            user=commenter, post=post, content="Comment"
        )

        authenticated_client.force_authenticate(user=author)

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post.id, "comment_id": comment.id},
        )
        response = authenticated_client.delete(url)

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert Comment.objects.filter(id=comment.id).exists()

    def test_superuser_can_delete_any_comment(
        self, superuser_client, create_user, create_post
    ):
        author = create_user(email="author@test.com")
        post = create_post(author=author, read_permission="public")
        comment = Comment.objects.create(user=author, post=post, content="Comment")

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post.id, "comment_id": comment.id},
        )
        response = superuser_client.delete(url)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Comment.objects.filter(id=comment.id).exists()

    def test_delete_comment_decrements_comments_count(
        self, authenticated_client, create_post
    ):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")
        comment = Comment.objects.create(user=author, post=post, content="Comment")

        post.refresh_from_db()
        assert post.comments_count == 1

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post.id, "comment_id": comment.id},
        )
        authenticated_client.delete(url)

        post.refresh_from_db()
        assert post.comments_count == 0

    def test_delete_comment_on_nonexistent_post(self, authenticated_client):
        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": 99999, "comment_id": 1},
        )
        response = authenticated_client.delete(url)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_nonexistent_comment(self, authenticated_client, create_post):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post.id, "comment_id": 99999},
        )
        response = authenticated_client.delete(url)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_comment_from_wrong_post(self, authenticated_client, create_post):
        author = authenticated_client.user
        post_a = create_post(author=author, read_permission="public", title="Post A")
        post_b = create_post(author=author, read_permission="public", title="Post B")
        comment = Comment.objects.create(user=author, post=post_a, content="Comment")

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post_b.id, "comment_id": comment.id},
        )
        response = authenticated_client.delete(url)

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert Comment.objects.filter(id=comment.id).exists()

    def test_unauthenticated_user_cannot_delete_comment(
        self, api_client, create_user, create_post
    ):
        author = create_user(email="author@test.com")
        post = create_post(author=author, read_permission="public")
        comment = Comment.objects.create(user=author, post=post, content="Comment")

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post.id, "comment_id": comment.id},
        )
        response = api_client.delete(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert Comment.objects.filter(id=comment.id).exists()


@pytest.mark.django_db
class TestNoEditEndpoints:
    """Verify that PUT and PATCH are not exposed on the comment endpoints."""

    def test_put_not_allowed_on_comments(self, authenticated_client, create_post):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")
        comment = Comment.objects.create(user=author, post=post, content="Original")

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post.id, "comment_id": comment.id},
        )
        response = authenticated_client.put(url, {"content": "Edited"})

        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

    def test_patch_not_allowed_on_comments(self, authenticated_client, create_post):
        author = authenticated_client.user
        post = create_post(author=author, read_permission="public")
        comment = Comment.objects.create(user=author, post=post, content="Original")

        url = reverse(
            "post-comment-detail",
            kwargs={"post_id": post.id, "comment_id": comment.id},
        )
        response = authenticated_client.patch(url, {"content": "Edited"})

        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
