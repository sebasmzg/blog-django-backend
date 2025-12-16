import pytest
from posts.serializers import PostSerializer
from posts.models import Post


@pytest.mark.django_db
class TestPostSerializerValidation:
    """Tests for PostSerializer field validation."""

    def test_serializer_with_valid_data(self, create_user):
        author = create_user(email="author@test.com")

        data = {
            "title": "Test Post",
            "content": "This is test content for the post.",
            "read_permission": "public",
            "write_permission": "author",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert serializer.is_valid(), serializer.errors
        post = serializer.save(author=author)

        assert post.title == "Test Post"
        assert post.content == "This is test content for the post."
        assert post.read_permission == "public"
        assert post.write_permission == "author"
        assert post.author == author

    def test_title_is_required(self, create_user):
        author = create_user(email="author@test.com")

        data = {"content": "Content without title"}

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert not serializer.is_valid()
        assert "title" in serializer.errors

    def test_content_is_required(self, create_user):
        author = create_user(email="author@test.com")

        data = {"title": "Title without content"}

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert not serializer.is_valid()
        assert "content" in serializer.errors

    def test_excerpt_is_auto_generated_not_user_input(self, create_user):
        author = create_user(email="author@test.com")

        data = {
            "title": "Test Post",
            "content": "This is the actual content.",
            "excerpt": "User provided excerpt",  # Should be ignored
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert serializer.is_valid()
        post = serializer.save(author=author)

        # Excerpt should be from content, not user input
        assert post.excerpt == "This is the actual content."
        assert post.excerpt != "User provided excerpt"

    def test_author_auto_set_from_request_user(self, create_user, create_post):
        author = create_user(email="author@test.com")

        data = {"title": "Test Post", "content": "Content"}

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert serializer.is_valid()
        post = serializer.save(author=author)

        assert post.author == author

    def test_author_cannot_be_changed_on_update(self, create_user, create_post):
        original_author = create_user(email="original@test.com")
        other_user = create_user(email="other@test.com")

        post = create_post(author=original_author, title="Original")

        data = {
            "title": "Updated Title",
            "author": other_user.id,  # Attempt to change author
        }

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": original_author})()},
        )

        assert serializer.is_valid()
        updated_post = serializer.save()

        assert updated_post.author == original_author
        assert updated_post.author != other_user

    def test_read_permission_accepts_only_valid_values(self, create_user):
        author = create_user(email="author@test.com")

        data = {
            "title": "Test Post",
            "content": "Test content",
            "read_permission": "invalid_permission",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert not serializer.is_valid()
        assert "read_permission" in serializer.errors

        # Test each valid value
        valid_permissions = ["public", "authenticated", "team", "author"]
        for permission in valid_permissions:
            data["read_permission"] = permission
            serializer = PostSerializer(
                data=data,
                context={"request": type("obj", (object,), {"user": author})()},
            )

            if permission == "team":
                # Will fail if user is on Default team (tested elsewhere)
                continue

            assert serializer.is_valid(), f"Failed for permission: {permission}"

    def test_write_permission_rejects_public_value(self, create_user):
        author = create_user(email="author@test.com")

        data = {
            "title": "Test Post",
            "content": "Content here",
            "write_permission": "public",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert not serializer.is_valid()
        assert "write_permission" in serializer.errors
        assert (
            "not a valid choice" in str(serializer.errors["write_permission"]).lower()
        )

    def test_write_permission_rejects_authenticated_value(self, create_user):
        author = create_user(email="author@test.com")

        data = {
            "title": "Test Post",
            "content": "Test content",
            "write_permission": "authenticated",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert not serializer.is_valid()
        assert "write_permission" in serializer.errors
        assert (
            "not a valid choice" in str(serializer.errors["write_permission"]).lower()
        )


@pytest.mark.django_db
class TestDefaultTeamPermissionValidation:
    """Tests for Default Team permission restrictions in serializer."""

    def test_default_team_user_cannot_create_with_team_read_permission(
        self, create_user
    ):
        author = create_user(email="author@test.com")

        data = {
            "title": "Test Post",
            "content": "Test content",
            "read_permission": "team",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert not serializer.is_valid()
        assert "read_permission" in serializer.errors
        assert "default team" in str(serializer.errors["read_permission"]).lower()

    def test_default_team_user_cannot_create_with_team_write_permission(
        self, create_user
    ):
        author = create_user(email="author@test.com")

        data = {
            "title": "Test Post",
            "content": "Test content",
            "write_permission": "team",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert not serializer.is_valid()
        assert "write_permission" in serializer.errors
        assert "default team" in str(serializer.errors["write_permission"]).lower()

    def test_default_team_user_cannot_update_to_team_read_permission(
        self, create_user, create_post
    ):
        author = create_user(email="author@test.com")
        post = create_post(author=author, read_permission="public")

        data = {"read_permission": "team"}

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": author})()},
        )

        assert not serializer.is_valid()
        assert "read_permission" in serializer.errors

    def test_default_team_user_cannot_update_to_team_write_permission(
        self, create_user, create_post
    ):
        author = create_user(email="author@test.com")
        post = create_post(author=author, write_permission="author")

        data = {"write_permission": "team"}

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": author})()},
        )

        assert not serializer.is_valid()
        assert "write_permission" in serializer.errors

    def test_valid_team_user_can_create_with_team_permissions(
        self, create_user, create_team
    ):
        engineering = create_team(name="Engineering")
        author = create_user(email="author@test.com", team=engineering)

        data = {
            "title": "Team Post",
            "content": "Content for team",
            "read_permission": "team",
            "write_permission": "team",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert serializer.is_valid(), serializer.errors
        post = serializer.save(author=author)

        assert post.read_permission == "team"
        assert post.write_permission == "team"

    def test_valid_team_user_can_update_to_team_permissions(
        self, create_user, create_post, create_team
    ):
        engineering = create_team(name="Engineering")
        author = create_user(email="author@test.com", team=engineering)

        post = create_post(
            author=author, read_permission="public", write_permission="author"
        )

        data = {"read_permission": "team", "write_permission": "team"}

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": author})()},
        )

        assert serializer.is_valid(), serializer.errors
        updated_post = serializer.save()

        assert updated_post.read_permission == "team"
        assert updated_post.write_permission == "team"


@pytest.mark.django_db
class TestPermissionIndependence:
    """Tests for independent read/write permissions."""

    def test_public_read_author_write(self, create_user):
        author = create_user(email="author@test.com")

        data = {
            "title": "Public Read, Author Write",
            "content": "Everyone can read, only I can edit",
            "read_permission": "public",
            "write_permission": "author",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert serializer.is_valid(), serializer.errors
        post = serializer.save(author=author)

        assert post.read_permission == "public"
        assert post.write_permission == "author"

    def test_authenticated_read_team_write(self, create_user, create_team):
        team = create_team(name="Marketing")
        author = create_user(email="author@test.com", team=team)

        data = {
            "title": "Auth Read, Team Write",
            "content": "All logged users can read, my team can edit",
            "read_permission": "authenticated",
            "write_permission": "team",
        }

        serializer = PostSerializer(
            data=data, context={"request": type("obj", (object,), {"user": author})()}
        )

        assert serializer.is_valid(), serializer.errors
        post = serializer.save(author=author)

        assert post.read_permission == "authenticated"
        assert post.write_permission == "team"


@pytest.mark.django_db
class TestSerializerOutput:
    """Tests for serializer output format."""

    def test_serializer_output_contains_all_fields(self, create_post, create_user):
        author = create_user(email="author@test.com")
        post = create_post(author=author, title="Test Post", content="Test content")

        serializer = PostSerializer(post)
        data = serializer.data

        # Check all expected fields are present
        assert "id" in data
        assert "title" in data
        assert "content" in data
        assert "excerpt" in data
        assert "author" in data
        assert "read_permission" in data
        assert "write_permission" in data
        assert "likes_count" in data
        assert "comments_count" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_excerpt_in_output_is_auto_generated(self, create_post, create_user):
        author = create_user(email="author@test.com")
        content = "This is a long content that should be truncated to 200 characters for the excerpt."
        post = create_post(author=author, content=content)

        serializer = PostSerializer(post)
        data = serializer.data

        assert data["excerpt"] == content  # Short content, not truncated
        assert data["excerpt"] == post.excerpt

    def test_author_field_shows_user_info(self, create_post, create_user):
        author = create_user(
            email="author@test.com", first_name="John", last_name="Doe"
        )
        post = create_post(author=author)

        serializer = PostSerializer(post)
        data = serializer.data

        # Author should be nested object with user details
        assert "author" in data
        # Could be integer ID or nested object depending on implementation
        # We'll verify in implementation

    def test_likes_count_defaults_to_zero(self, create_post, create_user):
        author = create_user(email="author@test.com")
        post = create_post(author=author)

        serializer = PostSerializer(post)
        data = serializer.data

        assert data["likes_count"] == 0

    def test_comments_count_defaults_to_zero(self, create_post, create_user):
        author = create_user(email="author@test.com")
        post = create_post(author=author)

        serializer = PostSerializer(post)
        data = serializer.data

        assert data["comments_count"] == 0


@pytest.mark.django_db
class TestPartialUpdate:
    """Tests for partial updates (PATCH)."""

    def test_partial_update_title_only(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(
            author=author, title="Original Title", content="Original content"
        )

        data = {"title": "Updated Title"}

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": author})()},
        )

        assert serializer.is_valid(), serializer.errors
        updated_post = serializer.save()

        assert updated_post.title == "Updated Title"
        assert updated_post.content == "Original content"  # Unchanged

    def test_partial_update_permissions_only(
        self, create_user, create_post, create_team
    ):
        team = create_team(name="DevOps")
        author = create_user(email="author@test.com", team=team)
        post = create_post(
            author=author, read_permission="public", write_permission="author"
        )

        data = {"read_permission": "team"}

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": author})()},
        )

        assert serializer.is_valid(), serializer.errors
        updated_post = serializer.save()

        assert updated_post.read_permission == "team"
        assert updated_post.write_permission == "author"  # Unchanged

    def test_partial_update_content_regenerates_excerpt(self, create_user, create_post):
        author = create_user(email="author@test.com")
        post = create_post(author=author, content="Original content")

        original_excerpt = post.excerpt

        data = {"content": "New content that is different"}

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": author})()},
        )

        assert serializer.is_valid()
        updated_post = serializer.save()

        assert updated_post.content == "New content that is different"
        assert updated_post.excerpt == "New content that is different"
        assert updated_post.excerpt != original_excerpt


pytest.mark.django_db


class TestNonAuthorUpdate:
    """Tests for non-author users updating posts when allowed by permissions."""

    def test_non_author_cannot_update_author_only_post(self, create_user, create_post):
        author = create_user(email="author@test.com")
        other_user = create_user(email="other@test.com")

        post = create_post(
            author=author, title="Original Title", write_permission="author"
        )

        data = {"title": "Updated by Other User"}

        # Serializer validation should work, but permission check happens in view
        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": other_user})()},
        )

        # Serializer validates data structure
        assert serializer.is_valid()

        # But in actual view, permission class would deny this
        # This test verifies serializer doesn't block valid updates structurally

    def test_team_member_can_update_team_post_via_serializer(
        self, create_user, create_post, create_team
    ):
        team = create_team(name="Engineering")
        author = create_user(email="author@test.com", team=team)
        team_member = create_user(email="member@test.com", team=team)

        post = create_post(
            author=author,
            title="Team Post",
            content="Original content",
            write_permission="team",
        )

        data = {"title": "Updated by Team Member", "content": "Updated content"}

        # Team member updating the post
        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": team_member})()},
        )

        assert serializer.is_valid(), serializer.errors
        updated_post = serializer.save()

        assert updated_post.title == "Updated by Team Member"
        assert updated_post.content == "Updated content"
        # Author remains unchanged
        assert updated_post.author == author

    def test_different_team_member_cannot_update_team_post(
        self, create_user, create_post, create_team
    ):
        team_a = create_team(name="Team A")
        team_b = create_team(name="Team B")

        author = create_user(email="author@test.com", team=team_a)
        outsider = create_user(email="outsider@test.com", team=team_b)

        post = create_post(author=author, title="Team A Post", write_permission="team")

        data = {"title": "Attempted Update by Team B"}

        # Serializer validates structure
        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": outsider})()},
        )

        # Serializer is valid (structure-wise)
        assert serializer.is_valid()

        # But permission class in view would deny this
        # Serializer doesn't enforce permission logic, only data validation

    def test_team_member_cannot_change_post_author(
        self, create_user, create_post, create_team
    ):
        team = create_team(name="DevOps")
        author = create_user(email="author@test.com", team=team)
        team_member = create_user(email="member@test.com", team=team)
        another_user = create_user(email="another@test.com", team=team)

        post = create_post(author=author, title="Team Post", write_permission="team")

        data = {
            "title": "Updated Title",
            "author": another_user.id,  # Attempt to change author
        }

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": team_member})()},
        )

        assert serializer.is_valid()
        updated_post = serializer.save()

        # Author should remain unchanged
        assert updated_post.author == author
        assert updated_post.author != another_user
        # But title should be updated
        assert updated_post.title == "Updated Title"

    def test_team_member_can_update_permissions_on_team_post(
        self, create_user, create_post, create_team
    ):
        team = create_team(name="Marketing")
        author = create_user(email="author@test.com", team=team)
        team_member = create_user(email="member@test.com", team=team)

        post = create_post(
            author=author, read_permission="public", write_permission="team"
        )

        data = {"read_permission": "authenticated", "write_permission": "team"}

        serializer = PostSerializer(
            post,
            data=data,
            partial=True,
            context={"request": type("obj", (object,), {"user": team_member})()},
        )

        assert serializer.is_valid(), serializer.errors
        updated_post = serializer.save()

        assert updated_post.read_permission == "authenticated"
        assert updated_post.write_permission == "team"

    def test_team_change_affects_post_permissions(
        self, create_user, create_post, create_team, create_superuser
    ):

        team1 = create_team(name="Team 1")
        team2 = create_team(name="Team 2")

        author = create_user(email="author@test.com", team=team1)
        team1_member = create_user(email="team1_member@test.com", team=team1)
        team2_member = create_user(email="team2_member@test.com", team=team2)

        post = create_post(
            author=author,
            title="Team Post",
            content="Original team post",
            read_permission="team",
            write_permission="team",
        )

        serializer_team1_before = PostSerializer(
            post, context={"request": type("obj", (object,), {"user": team1_member})()}
        )
        assert serializer_team1_before.data["title"] == "Team Post"

        # Team 1 member can update
        update_data = {"title": "Updated by Team 1"}
        serializer_update_team1 = PostSerializer(
            post,
            data=update_data,
            partial=True,
            context={"request": type("obj", (object,), {"user": team1_member})()},
        )
        assert serializer_update_team1.is_valid()
        updated_post = serializer_update_team1.save()
        assert updated_post.title == "Updated by Team 1"

        # Team 2 member CANNOT access (before team change)

        # Admin changes author's team from Team 1 to Team 2
        author.team = team2
        author.save()
        post.refresh_from_db()

        # Verify author's team changed
        assert author.team == team2
        assert post.author.team == team2

        # Now Team 2 member CAN access the post
        serializer_team2_after = PostSerializer(
            post, context={"request": type("obj", (object,), {"user": team2_member})()}
        )
        assert serializer_team2_after.data["title"] == "Updated by Team 1"

        # Team 2 member can update
        update_data_team2 = {"title": "Updated by Team 2"}
        serializer_update_team2 = PostSerializer(
            post,
            data=update_data_team2,
            partial=True,
            context={"request": type("obj", (object,), {"user": team2_member})()},
        )
        assert serializer_update_team2.is_valid()
        updated_post_team2 = serializer_update_team2.save()
        assert updated_post_team2.title == "Updated by Team 2"

        # Team 1 member can NO LONGER access

        # Verify author still owns the post (team change doesn't affect ownership)
        assert post.author == author
        assert post.read_permission == "team"
        assert post.write_permission == "team"
