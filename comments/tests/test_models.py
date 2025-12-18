import pytest
from django.contrib.auth import get_user_model
from django.db.utils import IntegrityError
from comments.models import Comment
from posts.models import Post

User = get_user_model()


@pytest.mark.django_db
class TestCommentModel:
    """Tests for Comment model."""

    def test_comment_creation(self, create_user, create_post):
        user = create_user(email='commenter@test.com')
        post = create_post(author=user)
        
        comment = Comment.objects.create(
            user=user,
            post=post,
            content='This is a great post!'
        )
        
        assert comment.id is not None
        assert comment.user == user
        assert comment.post == post
        assert comment.content == 'This is a great post!'
        assert comment.created_at is not None
        assert comment.updated_at is not None

    def test_comment_str_representation(self, create_user, create_post):
        user = create_user(email='user@test.com')
        post = create_post(author=user, title='My Post')
        
        comment = Comment.objects.create(
            user=user,
            post=post,
            content='Nice post!'
        )
        
        expected = f"Comment by {user.email} on {post.title}"
        assert str(comment) == expected

    def test_comment_requires_user(self, create_post, create_user):
        user = create_user(email="test@example.com")
        post = create_post(author=user)
        
        with pytest.raises(IntegrityError):
            Comment.objects.create(
                post=post,
                content='Anonymous comment'
            )

    def test_comment_requires_post(self, create_user):
        user = create_user()
        
        with pytest.raises(IntegrityError):
            Comment.objects.create(
                user=user,
                content='Comment without post'
            )

    def test_comment_requires_content(self, create_user, create_post):
        user = create_user(email='commenter@test.com')
        post = create_post(title='Test Post', author=user)
        
        with pytest.raises(IntegrityError):
            Comment.objects.create(
                user=user,
                post=post,
                content=None
            )

    def test_cascade_delete_when_post_deleted(self, create_user, create_post):
        user = create_user()
        post = create_post(author=user)
        
        comment1 = Comment.objects.create(user=user, post=post, content='Comment 1')
        comment2 = Comment.objects.create(user=user, post=post, content='Comment 2')
        
        assert Comment.objects.filter(post=post).count() == 2
        
        post.delete()
        
        assert Comment.objects.filter(id=comment1.id).count() == 0
        assert Comment.objects.filter(id=comment2.id).count() == 0

    def test_cascade_delete_when_user_deleted(self, create_user, create_post):
        user = create_user(email='commenter@test.com')
        author = create_user(email='author@test.com')
        post = create_post(author=author)
        
        comment = Comment.objects.create(user=user, post=post, content='My comment')
        
        assert Comment.objects.filter(id=comment.id).exists()
        
        user.delete()
        
        assert not Comment.objects.filter(id=comment.id).exists()

    def test_multiple_comments_per_post(self, create_user, create_post):
        user1 = create_user(email='user1@test.com')
        user2 = create_user(email='user2@test.com')
        post = create_post(author=user1)
        
        Comment.objects.create(user=user1, post=post, content='First comment')
        Comment.objects.create(user=user2, post=post, content='Second comment')
        Comment.objects.create(user=user1, post=post, content='Third comment')
        
        assert Comment.objects.filter(post=post).count() == 3

    def test_comment_ordering(self, create_user, create_post):
        user = create_user()
        post = create_post(author=user)
        
        comment1 = Comment.objects.create(user=user, post=post, content='First')
        comment2 = Comment.objects.create(user=user, post=post, content='Second')
        comment3 = Comment.objects.create(user=user, post=post, content='Third')
        
        comments = list(Comment.objects.filter(post=post))
        
        assert comments[0].id == comment1.id
        assert comments[1].id == comment2.id
        assert comments[2].id == comment3.id

    def test_comment_related_name_from_post(self, create_user, create_post):
        user = create_user()
        post = create_post(author=user)
        
        Comment.objects.create(user=user, post=post, content='Comment 1')
        Comment.objects.create(user=user, post=post, content='Comment 2')
        
        assert post.comments.count() == 2

    def test_comment_related_name_from_user(self, create_user, create_post):
        user = create_user()
        post1 = create_post(author=user, title='Post 1')
        post2 = create_post(author=user, title='Post 2')
        
        Comment.objects.create(user=user, post=post1, content='Comment on post 1')
        Comment.objects.create(user=user, post=post2, content='Comment on post 2')
        
        assert user.comments.count() == 2
        
    def test_comments_count_incremented(self, create_user, create_post):
        user = create_user()
        post = create_post(author=user)

        Comment.objects.create(user=user, post=post, content="Hi")
        post.refresh_from_db()

        assert post.comments_count == 1
        
    def test_comments_count_decremented_on_delete(self, create_user, create_post):
        user = create_user()
        post = create_post(author=user)

        comment = Comment.objects.create(user=user, post=post, content="Hi")
        comment.delete()
        post.refresh_from_db()

        assert post.comments_count == 0

    def test_comments_count_not_negative(self, create_user, create_post):
        user = create_user()
        post = create_post(author=user)

        comment = Comment.objects.create(user=user, post=post, content="Hi")
        comment.delete()
        comment.delete()  

        post.refresh_from_db()
        assert post.comments_count == 0


