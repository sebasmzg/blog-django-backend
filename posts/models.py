from rest_framework.exceptions import PermissionDenied
from django.conf import settings
from django.db import models


class Post(models.Model):
    PERMISSION_LEVELS = [
        ("public", "Public"),
        ("authenticated", "Authenticated"),
        ("team", "Team"),
        ("author", "Author"),
    ]
    
    PERMISSION_HIERARCHY = {
        "public": 0,
        "authenticated": 1,
        "team": 2,
        "author": 3,
    }

    WRITE_PERMISSION_CHOICES = [
        ("authenticated", "Authenticated"),
        ("author", "Author"),
        ("team", "Team"),
    ]

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts",
        help_text="Post author.",
    )

    team = models.ForeignKey(
        "users.Team",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posts",
        help_text="Team snapshot associated to this post.",
    )

    title = models.CharField(max_length=200, help_text="Post title.")

    content = models.TextField(help_text="Main content of the post.")

    excerpt = models.CharField(
        max_length=200,
        editable=False,
        blank=True,
        help_text="Short summary of the post.",
    )

    read_permission = models.CharField(
        max_length=20,
        choices=PERMISSION_LEVELS,
        default="public",
        help_text="Read permission level.",
    )

    write_permission = models.CharField(
        max_length=20,
        choices=WRITE_PERMISSION_CHOICES,
        default="author",
        help_text="Write permission level.",
    )

    likes_count = models.PositiveIntegerField(
        editable=False,
        default=0,
        help_text="Number of likes the post has received.",
    )

    comments_count = models.PositiveIntegerField(
        editable=False,
        default=0,
        help_text="Number of comments on the post.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True, help_text="Timestamp when the post was created."
    )

    updated_at = models.DateTimeField(
        auto_now=True, help_text="Timestamp when the post was last updated."
    )

    class Meta:
        db_table = "posts"
        ordering = ["-created_at"]
        verbose_name = "Post"
        verbose_name_plural = "Posts"
        indexes = [
            models.Index(fields=["-created_at"]),
            models.Index(fields=["author"]),
            models.Index(fields=["read_permission"]),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self._state.adding and self.team_id is None and getattr(self, "author_id", None):
            self.team = self.author.team

        if self.content:
            self.excerpt = self.content[:200]

        super().save(*args, **kwargs)

    def increment_likes_count(self):
        Post.objects.filter(pk=self.pk).update(likes_count=models.F("likes_count") + 1)
        self.refresh_from_db(fields=["likes_count"])

    def decrement_likes_count(self):
        Post.objects.filter(pk=self.pk, likes_count__gt=0).update(
            likes_count=models.F("likes_count") - 1
        )
        self.refresh_from_db(fields=["likes_count"])

    def increment_comments_count(self):
        Post.objects.filter(pk=self.pk).update(
            comments_count=models.F("comments_count") + 1
        )
        self.refresh_from_db(fields=["comments_count"])

    def decrement_comments_count(self):
        Post.objects.filter(pk=self.pk, comments_count__gt=0).update(
            comments_count=models.F("comments_count") - 1
        )
        self.refresh_from_db(fields=["comments_count"])

    def can_read(self, user):
        if user and user.is_superuser:
            return True

        permission = self.read_permission
        # public post are readable by anyone
        if permission == "public":
            return True
        # for other permissions, authentication is required
        if not user or not user.is_authenticated:
            return False

        if permission == "authenticated":
            return True

        if permission == "team":
            if not user.team or not self.team:
                return False

            # avoid 'Default' team having team permissions
            if user.team.name == "Default" or self.team.name == "Default":
                return False

            return user.team == self.team

        if permission == "author":
            return user == self.author

        return False

    def can_write(self, user):
        if user and getattr(user, "is_superuser", False):
            return True

        permission = self.write_permission

        if not user or not user.is_authenticated:
            return False

        if permission == "authenticated":
            return True

        if permission == "team":
            if not user.team or not self.team:
                return False

            if user.team.name == "Default" or self.team.name == "Default":
                return False

            return user.team == self.team

        if permission == "author":
            return user == self.author

        return False
