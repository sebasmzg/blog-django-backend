from django.db import models
from django.conf import settings


class Comment(models.Model):
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comments',
        help_text='User who created the comment.'
    )
    
    post = models.ForeignKey(
        'posts.Post',
        on_delete=models.CASCADE,
        related_name='comments',
        help_text='Post being commented on.'
    )
    
    content = models.TextField(
        help_text='Content of the comment.'
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text='Timestamp when comment was created.'
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text='Timestamp when comment was last updated.'
    )
    
    class Meta:
        db_table = 'comments'
        ordering = ['created_at']
        verbose_name = 'Comment'
        verbose_name_plural = 'Comments'
        indexes = [
            models.Index(fields=['post', 'created_at']),
            models.Index(fields=['user']),
        ]
    
    def __str__(self):
        return f"Comment by {self.user.email} on {self.post.title}"
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new:
            self.post.increment_comments_count()
    
    def delete(self, *args, **kwargs):
        if self.pk is None:
            return
        
        post = self.post
        super().delete(*args, **kwargs)
        post.decrement_comments_count()