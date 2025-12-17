import pytest
from rest_framework import status
from likes.models import Like


@pytest.mark.django_db
class TestLikeListAPI:
    """Tests for listing likes endpoint"""

    def test_list_likes_endpoint_exists(self, authenticated_client):
        response = authenticated_client.get("/api/likes/")
        assert response.status_code == status.HTTP_200_OK

    def test_can_filter_likes_by_post(self, authenticated_client, create_post):
        post1 = create_post(author=authenticated_client.user)
        post2 = create_post(author=authenticated_client.user)

        Like.objects.create(user=authenticated_client.user, post=post1)
        Like.objects.create(user=authenticated_client.user, post=post2)

        response = authenticated_client.get(f"/api/likes/?post={post1.id}")

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["post"]["id"] == post1.id

    def test_can_filter_likes_by_user(
        self, authenticated_client, create_user, create_post
    ):
        other_user = create_user()
        post = create_post(author=authenticated_client.user)

        Like.objects.create(user=authenticated_client.user, post=post)
        Like.objects.create(user=other_user, post=post)

        response = authenticated_client.get(
            f"/api/likes/?user={authenticated_client.user.id}"
        )

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["user"]["id"] == authenticated_client.user.id

    def test_user_cannot_see_likes_of_unreadable_post(
        self, authenticated_client, create_user, create_team, create_post
    ):
        team_a = create_team(name="Team A")
        team_b = create_team(name="Team B")

        author = create_user(team=team_a)
        authenticated_client.user.team = team_b
        authenticated_client.user.save()

        post = create_post(
            author=author,
            read_permission="team",
        )

        Like.objects.create(user=author, post=post)

        response = authenticated_client.get("/api/likes/")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["results"] == []

    def test_user_can_see_likes_of_readable_post(
        self, authenticated_client, create_team, create_user, create_post
    ):
        team = create_team(name="Engineering")
        author = create_user(team=team)

        authenticated_client.user.team = team
        authenticated_client.user.save()

        post = create_post(
            author=author,
            read_permission="team",
        )

        Like.objects.create(user=author, post=post)

        response = authenticated_client.get("/api/likes/")

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1

    def test_pagination_limits_likes_to_20(
        self, authenticated_client, create_user, create_post
    ):
        post = create_post(author=authenticated_client.user)

        for _ in range(25):
            user = create_user()
            Like.objects.create(user=user, post=post)

        response = authenticated_client.get("/api/likes/")

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 20

    def test_pagination_metadata_is_present(
        self, authenticated_client, create_user, create_post
    ):
        post = create_post(author=authenticated_client.user)

        for _ in range(21):
            user = create_user()
            Like.objects.create(user=user, post=post)

        response = authenticated_client.get("/api/likes/")

        data = response.data

        assert "current_page" in data
        assert "total_pages" in data
        assert "total_count" in data
        assert "next" in data
        assert "previous" in data
        assert "results" in data

        assert data["current_page"] == 1
        assert data["total_pages"] == 2
        assert data["total_count"] == 21
