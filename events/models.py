from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone

class Event(models.Model):
    """Event model for the platform"""
    LANGUAGE_CHOICES = [
        ('EN', 'English'),
        ('ES', 'Spanish'),
        ('FR', 'French'),
        ('DE', 'German'),
        ('IT', 'Italian'),
        ('PT', 'Portuguese'),
        ('ZH', 'Chinese'),
        ('JA', 'Japanese'),
    ]
    
    title = models.CharField(max_length=255)
    description = models.TextField()
    language = models.CharField(max_length=2, choices=LANGUAGE_CHOICES)
    location = models.CharField(max_length=255)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.IntegerField(validators=[MinValueValidator(1)], null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='facilitated_events')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['starts_at']
        indexes = [
            models.Index(fields=['starts_at']),
            models.Index(fields=['language']),
            models.Index(fields=['location']),
            models.Index(fields=['created_by']),
        ]
    
    def __str__(self):
        return self.title
    
    @property
    def is_active(self):
        """Check if event is currently active/ongoing"""
        now = timezone.now()
        return self.starts_at <= now <= self.ends_at
    
    @property
    def available_seats(self):
        """Calculate available seats"""
        if self.capacity is None:
            return None
        enrolled_count = self.enrollments.filter(status='enrolled').count()
        return max(0, self.capacity - enrolled_count)


class Enrollment(models.Model):
    """Enrollment model for Seeker to join Events"""
    STATUS_CHOICES = [
        ('enrolled', 'Enrolled'),
        ('canceled', 'Canceled'),
    ]
    
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='enrollments')
    seeker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='enrolled')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['event', 'seeker']
        ordering = ['-enrolled_at']
        indexes = [
            models.Index(fields=['event', 'seeker']),
            models.Index(fields=['seeker', 'status']),
        ]
    
    def __str__(self):
        return f"{self.seeker.email} - {self.event.title}"


class OTP(models.Model):
    """OTP model for email verification"""
    email = models.EmailField()
    otp = models.CharField(max_length=6)
    is_verified = models.BooleanField(default=False)
    attempts = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['is_verified']),
        ]
    
    def __str__(self):
        return f"OTP for {self.email}"
    
    @property
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    @property
    def attempts_remaining(self):
        return max(0, 3 - self.attempts)


class UserRole(models.Model):
    """User role assignment"""
    ROLE_CHOICES = [
        ('seeker', 'Seeker'),
        ('facilitator', 'Facilitator'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_role')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.email} - {self.role}"
