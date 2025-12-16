from django.db import models
from django.conf import settings
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

class Like(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='likes'
    )
    post = models.ForeignKey(
        'posts.Post',
        on_delete=models.CASCADE,
        related_name='likes'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'post')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['post', '-created_at']),
        ]
        
    def __str__(self):
        return f"Like by {self.user.email} on Post ID {self.post.id}"
    
# Signal to update like count on Post model 
@receiver(post_save, sender=Like)
def increment_likes_count(sender, instance, created, **kwargs):
    if created:
        instance.post.likes_count = models.F('likes_count') + 1
        instance.post.save(update_fields=['likes_count'])
        
@receiver(post_delete, sender=Like)
def decrement_likes_count(sender, instance, **kwargs):
    # use update() to avoid triggering save signals
    from posts.models import Post 
    Post.objects.filter(id=instance.post.id).update(likes_count=models.F('likes_count') - 1)
