from django.db import models
from django.conf import settings
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import F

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
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'post'],
                name='unique_user_post_like'
            )
        ]
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Like by {self.user.email} on Post ID {self.post.id}"
    
@receiver(post_save, sender=Like)
def sync_like_create(sender, instance, created, **kwargs):
    if created:
        instance.post.likes_count = F('likes_count') + 1
        instance.post.save(update_fields=['likes_count'])

@receiver(post_delete, sender=Like)
def sync_like_delete(sender, instance, **kwargs):
    instance.post.likes_count = F('likes_count') - 1
    instance.post.save(update_fields=['likes_count'])