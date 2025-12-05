from django.contrib.auth.models import AbstractUser
from django.db import models
from django.forms import ValidationError

def get_default_team():
    from users.models import Team
    team, _ = Team.objects.get_or_create(
        name='Default',
        defaults={'description': 'Default team for new users'}
    )
    return team.id

class Team(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'teams'
        ordering = ['name']
        verbose_name = 'Team'
        verbose_name_plural = 'Teams'

    def __str__(self):
        return self.name
    
    def clean(self):
        if self.name is None:
            raise ValidationError({'name': 'Team name cannot be empty.'})
        
        cleaned = self.name.strip()
        if cleaned == '':
            from django.core.exceptions import ValidationError
            raise ValidationError({'name': 'Team name cannot be empty or only spaces.'})
        self.name = cleaned
        
    def save(self, *args, **kwargs):
        self.full_clean(exclude=['name'])
        super().save(*args, **kwargs)

class User(AbstractUser):
    email = models.EmailField(
        'email address',
        unique=True,
        error_messages={
            'unique': "A user with that email already exists.",
        },
    )
    
    team = models.ForeignKey(
        Team,
        on_delete=models.SET_DEFAULT,
        default=get_default_team,
        related_name='members',
        help_text = 'Team assignment (admin only)'
    )
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users'
        ordering = ['-date_joined']
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        
    def __str__(self):
        return self.email
    
    def clean(self):
        if not self.email:
            raise ValidationError({'email': 'Email cannot be empty.'})
        

    
    def save(self, *args, **kwargs):
        if self.email:
            self.username = self.email
            
        super().save(*args, **kwargs)