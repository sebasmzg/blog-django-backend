from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.forms import ValidationError


def get_default_team():
    from users.models import Team

    try:
        team, _ = Team.objects.get_or_create(
            name="Default", defaults={"description": "Default team for new users"}
        )
        return team.id
    except Exception:
        return None


class Team(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "teams"
        ordering = ["name"]
        verbose_name = "Team"
        verbose_name_plural = "Teams"

    def __str__(self):
        return self.name

    def clean(self):
        if self.name is None:
            raise ValidationError({"name": "Team name cannot be empty."})

        cleaned = self.name.strip()
        if cleaned == "":
            from django.core.exceptions import ValidationError

            raise ValidationError({"name": "Team name cannot be empty or only spaces."})
        self.name = cleaned
        
    def delete(self, *args, **kwargs):
        """Validate team data before saving."""
        if self.name == "Default":
            raise ValidationError(
                "Cannot delete the Default team. This team is required for system operation."
            )
        super().delete(*args, **kwargs)

    def save(self, *args, **kwargs):
        self.full_clean(exclude=["name"])
        super().save(*args, **kwargs)


class UserManager(BaseUserManager):
    def _create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The given email must be set")

        email = self.normalize_email(email).lower()

        extra_fields.pop("username", None)

        user = self.model(username=email, email=email, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_user(self, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    email = models.EmailField(
        "email address",
        unique=True,
        error_messages={
            "unique": "A user with that email already exists.",
        },
    )

    team = models.ForeignKey(
        Team,
        on_delete=models.SET_DEFAULT,
        default=get_default_team,
        related_name="members",
        help_text="Team assignment (admin only)",
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "users"
        ordering = ["-date_joined"]
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self):
        return self.email

    def clean(self):
        if not self.email:
            raise ValidationError({"email": "Email cannot be empty."})

        self.email = self.email.lower().strip()

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower().strip()
            self.username = self.email

        super().save(*args, **kwargs)
