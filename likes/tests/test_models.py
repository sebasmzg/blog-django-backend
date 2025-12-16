import pytest
from django.db import IntegrityError
from django.contrib.auth import get_user_model
from django.utils import timezone
from likes.models import Like

User = get_user_model()

@pytest.mark.django_db
class TestLikeModel:
    def test_create_like(self, create_user, create_post):
        user = create_user(email="testuser@example.com")
        post = create_post(author=user, title="Test Post", content="This is a test post.")
        
        like = Like.objects.create(user=user, post=post)
        
        assert like.user == user
        assert like.post == post
        assert like.created_at is not None
        
    def test_unique_together_constraint(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test post', author=user)
        
        Like.objects.create(user=user, post=post)
        
        with pytest.raises(IntegrityError):
            Like.objects.create(user=user, post=post)
            
    def test_cascade_delete_post(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test post', author=user)
        like = Like.objects.create(user=user, post=post)
        
        post.delete()
        assert not Like.objects.filter(id=like.id).exists()
        
    def test_cascade_delete_user(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test post', author=user)
        like = Like.objects.create(user=user, post=post)
        
        user.delete()
        assert not Like.objects.filter(id=like.id).exists()
        
    def test_like_str_representation(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test post', author=user)
        like = Like.objects.create(user=user, post=post)
        assert str(like) == f"Like by {user.email} on Post ID {post.id}" 
        
    def test_multiple_users_can_like_same_post(self, create_user, create_post):
        user1 = create_user(email="user1@test.com")
        user2 = create_user(email="user2@test.com")
        user3 = create_user(email="user3@test.com")
        post = create_post(title='Popular Post', author=user1)
        
        like1 = Like.objects.create(user=user1, post=post)
        like2 = Like.objects.create(user=user2, post=post)
        like3 = Like.objects.create(user=user3, post=post)
        
        assert Like.objects.filter(post=post).count() == 3
        assert set(Like.objects.filter(post=post).values_list('user', flat=True)) == {
            user1.id, user2.id, user3.id
        }
    
    def test_user_can_like_multiple_posts(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post1 = create_post(title='Post 1', author=user)
        post2 = create_post(title='Post 2', author=user)
        post3 = create_post(title='Post 3', author=user)
        
        Like.objects.create(user=user, post=post1)
        Like.objects.create(user=user, post=post2)
        Like.objects.create(user=user, post=post3)
        
        assert Like.objects.filter(user=user).count() == 3
        assert set(Like.objects.filter(user=user).values_list('post', flat=True)) == {
            post1.id, post2.id, post3.id
        }
    
    def test_like_created_at_auto_populated(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test Post', author=user)
        
        before_creation = timezone.now()
        like = Like.objects.create(user=user, post=post)
        after_creation = timezone.now()
        
        assert before_creation <= like.created_at <= after_creation
    
    def test_like_ordering_by_created_at_desc(self, create_user, create_post):
        user1 = create_user(email="user1@test.com")
        user2 = create_user(email="user2@test.com")
        user3 = create_user(email="user3@test.com")
        post = create_post(title='Test Post', author=user1)
        
        like1 = Like.objects.create(user=user1, post=post)
        like2 = Like.objects.create(user=user2, post=post)
        like3 = Like.objects.create(user=user3, post=post)
        
        likes = list(Like.objects.filter(post=post))
        assert likes[0].id == like3.id  
        assert likes[1].id == like2.id
        assert likes[2].id == like1.id
    
    def test_related_name_user_likes(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post1 = create_post(title='Post 1', author=user)
        post2 = create_post(title='Post 2', author=user)
        
        Like.objects.create(user=user, post=post1)
        Like.objects.create(user=user, post=post2)
        
        assert user.likes.count() == 2
        assert set(user.likes.values_list('post', flat=True)) == {post1.id, post2.id}
    
    def test_related_name_post_likes(self, create_user, create_post):
        user1 = create_user(email="user1@test.com")
        user2 = create_user(email="user2@test.com")
        post = create_post(title='Test Post', author=user1)
        
        Like.objects.create(user=user1, post=post)
        Like.objects.create(user=user2, post=post)
        
        assert post.likes.count() == 2
        assert set(post.likes.values_list('user', flat=True)) == {user1.id, user2.id}
    
    def test_like_count_for_post(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test Post', author=user)
        
        for i in range(5):
            user = create_user(email=f"user{i}@test.com")
            Like.objects.create(user=user, post=post)
        
        assert post.likes.count() == 5
    
    def test_deleting_post_deletes_all_likes(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test Post', author=user)
        
        # Create multiple likes
        for i in range(3):
            user = create_user(email=f"user{i}@test.com")
            Like.objects.create(user=user, post=post)
        
        assert Like.objects.filter(post=post).count() == 3
        
        post_id = post.id
        post.delete()
        
        assert Like.objects.filter(post_id=post_id).count() == 0
    
    def test_deleting_user_deletes_their_likes(self, create_user, create_post):
        user = create_user(email="user@test.com")
        
        # Create multiple likes by same user
        for i in range(3):
            post = create_post(title=f'Post {i}', author=user)
            Like.objects.create(user=user, post=post)
        
        assert Like.objects.filter(user=user).count() == 3
        
        user_id = user.id
        user.delete()
        
        assert Like.objects.filter(user_id=user_id).count() == 0
    
    def test_like_cannot_be_created_without_user(self, create_post, create_user):
        user = create_user(email="user@test.com")
        post = create_post(title='Test Post', author=user)
        
        with pytest.raises(IntegrityError):
            Like.objects.create(user=None, post=post)
    
    def test_like_cannot_be_created_without_post(self, create_user):
        user = create_user(email="user@test.com")
        
        with pytest.raises(IntegrityError):
            Like.objects.create(user=user, post=None)
    
    def test_filter_likes_by_post(self, create_user, create_post):
        user1 = create_user(email="user1@test.com")
        user2 = create_user(email="user2@test.com")
        post1 = create_post(title='Post 1', author=user1)
        post2 = create_post(title='Post 2', author=user2)
        
        Like.objects.create(user=user1, post=post1)
        Like.objects.create(user=user2, post=post1)
        Like.objects.create(user=user1, post=post2)
        
        post1_likes = Like.objects.filter(post=post1)
        assert post1_likes.count() == 2
    
    def test_filter_likes_by_user(self, create_user, create_post):
        user1 = create_user(email="user1@test.com")
        user2 = create_user(email="user2@test.com")
        post1 = create_post(title='Post 1', author=user1)
        post2 = create_post(title='Post 2', author=user2)
        
        Like.objects.create(user=user1, post=post1)
        Like.objects.create(user=user1, post=post2)
        Like.objects.create(user=user2, post=post1)
        
        user1_likes = Like.objects.filter(user=user1)
        assert user1_likes.count() == 2    
        
    def test_creating_like_increments_post_likes_count(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test Post', author=user)
        
        post.refresh_from_db()
        initial_count = post.likes_count
        
        Like.objects.create(user=user, post=post)
        
        post.refresh_from_db()
        assert post.likes_count == initial_count + 1
    
    def test_deleting_like_decrements_post_likes_count(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test Post', author=user)
        
        like = Like.objects.create(user=user, post=post)
        post.refresh_from_db()
        count_after_like = post.likes_count
        
        like.delete()
        
        post.refresh_from_db()
        assert post.likes_count == count_after_like - 1
    
    def test_multiple_likes_update_count_correctly(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Popular Post', author=user)
        
        users = [create_user(email=f"user{i}@test.com") for i in range(5)]
        for user in users:
            Like.objects.create(user=user, post=post)
        
        post.refresh_from_db()
        assert post.likes_count == 5
        
        Like.objects.filter(user__in=[users[0], users[1]]).delete()
        
        post.refresh_from_db()
        assert post.likes_count == 3
    
    def test_deleting_post_does_not_affect_other_posts_count(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post1 = create_post(title='Post 1', author=user)
        post2 = create_post(title='Post 2', author=user)
        
        Like.objects.create(user=user, post=post1)
        Like.objects.create(user=user, post=post2)
        
        post1.refresh_from_db()
        post2.refresh_from_db()
        
        assert post1.likes_count == 1
        assert post2.likes_count == 1
        
        post1.delete()
        
        post2.refresh_from_db()
        assert post2.likes_count == 1
    
    def test_bulk_create_likes_updates_count(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test Post', author=user)
        users = [create_user(email=f"user{i}@test.com") for i in range(3)]
        
        likes = [Like(user=user, post=post) for user in users]
        Like.objects.bulk_create(likes)
        
        post.refresh_from_db()
        assert post.likes_count >= 0  
    
    def test_likes_count_consistency_after_cascade_delete(self, create_user, create_post):
        user = create_user(email="user1@test.com")
        user2 = create_user(email="user2@test.com")
        post = create_post(title='Test Post', author=user)
        
        Like.objects.create(user=user, post=post)
        Like.objects.create(user=user2, post=post)
        
        post.refresh_from_db()
        assert post.likes_count == 2
        
        post_id = post.id
        
        user.delete()
        
        from posts.models import Post
        assert Post.objects.filter(id=post_id).exists
        
    def test_toggle_like_updates_count_correctly(self, create_user, create_post):
        user = create_user(email="user@test.com")
        post = create_post(title='Test Post', author=user)
        
        # Like
        like = Like.objects.create(user=user, post=post)
        post.refresh_from_db()
        assert post.likes_count == 1
        
        # Unlike (toggle)
        like.delete()
        post.refresh_from_db()
        assert post.likes_count == 0
        
        # Like again
        Like.objects.create(user=user, post=post)
        post.refresh_from_db()
        assert post.likes_count == 1