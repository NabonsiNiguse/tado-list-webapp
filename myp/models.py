from django.db import models
from django.contrib.auth.models import User

from django.utils import timezone
from django.core.serializers.json import DjangoJSONEncoder


# ===== Team Models =====
class Project(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    # Tasks and Teams are already handled via related_name in Task and Team
    # Documents also handled via related_name in Document

    def __str__(self):
        return self.name


class Team(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    members = models.ManyToManyField(User, blank=True, related_name='teams')
    projects = models.ManyToManyField('Project', blank=True, related_name='teams_m2m')  # unique related_name
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name



class Document(models.Model):
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="documents/")
    project = models.ForeignKey('Project', on_delete=models.CASCADE, related_name='documents')

    def __str__(self):
        return self.title




# ===== Event Models =====
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Event(models.Model):
    STATUS_CHOICES = [
        ('Live', 'Live'),
        ('Scheduled', 'Scheduled'),
        ('Ended', 'Ended'),
    ]

    CATEGORY_CHOICES = [
        ('Business', 'Business'),
        ('Technology', 'Technology'),
        ('Education', 'Education'),
        ('Product', 'Product'),
        ('Entertainment', 'Entertainment'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(default="No description provided")
    full_description = models.TextField(blank=True, null=True)
    link = models.URLField(default="https://example.com")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Scheduled')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hosted_events', null=True, blank=True)
    viewers = models.PositiveIntegerField(default=0)
    likes = models.PositiveIntegerField(default=0)
    shares = models.PositiveIntegerField(default=0)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='Business')
    tags = models.CharField(max_length=200, blank=True)  # Comma separated tags
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

   

    def __str__(self):
        return self.title

    @property
    def tag_list(self):
        return [tag.strip() for tag in self.tags.split(',')] if self.tags else []


class EventParticipants(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} joined {self.event.title}"


# ===== Task Models =====
class Task(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="created_tasks")
    assigned_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name="assigned_tasks", null=True, blank=True)
    due_date = models.DateTimeField(blank=True, null=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium', blank=True)
    complete = models.BooleanField(default=False)
    attachment = models.FileField(upload_to='task_attachments/', blank=True, null=True)
    voice_note = models.FileField(upload_to='voice_notes/', blank=True, null=True)
    alarm_time = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_recurring = models.BooleanField(default=False)

    # Keep ForeignKey to Project
    project = models.ForeignKey('Project', on_delete=models.CASCADE, related_name='tasks', null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def get_priority_class(self):
        return {
            'low': 'bg-info',
            'medium': 'bg-primary',
            'high': 'bg-warning',
            'urgent': 'bg-danger',
        }.get(self.priority, 'bg-secondary')

class TaskAssignedTo(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} assigned to {self.task.title}"


class TaskRating(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='ratings')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    stars = models.PositiveSmallIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['task', 'user']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.stars} stars by {self.user.username} for {self.task.title}"


# ===== Notifications =====
class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    text = models.CharField(max_length=200)
    link = models.URLField(blank=True, null=True)
    notification_type = models.CharField(max_length=50, default='info')
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.username}: {self.text}"


# ===== Team Activity =====
class TeamActivity(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=255)
    target_task = models.ForeignKey(Task, blank=True, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username}: {self.action}"


# ===== Live Stream =====
class LiveStream(models.Model):
    title = models.CharField(max_length=200)
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hosted_streams')
    link = models.URLField(help_text="Embed or meeting link")
    scheduled_time = models.DateTimeField()
    status_choices = [
        ('live', 'Live'),
        ('scheduled', 'Scheduled'),
        ('ended', 'Ended')
    ]
    status = models.CharField(max_length=10, choices=status_choices, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-scheduled_time']

    def __str__(self):
        return f"{self.title} ({self.status})"


# ===== Uploaded Files =====
class UploadedFile(models.Model):
    file = models.FileField(upload_to='uploads/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file.name


# ===== Roles & Team Members =====
class Role(models.Model):
    name = models.CharField(max_length=100)
    permissions = models.TextField(blank=True)

    def __str__(self):
        return self.name


class TeamMember(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    tasks_completed = models.IntegerField(default=0)
    rating = models.FloatField(default=0.0)

    def __str__(self):
        return self.name


# ===== Recycle Bin =====
class RecycleBinItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    deleted_at = models.DateTimeField(auto_now_add=True)
    restored = models.BooleanField(default=False)

    def __str__(self):
        return self.name
    
    # ===== Messaging =====
class Message(models.Model):
    sender = models.ForeignKey(User, related_name='sent_messages', on_delete=models.CASCADE)
    receiver = models.ForeignKey(User, related_name='received_messages', on_delete=models.CASCADE)
    text = models.TextField()
    read = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.sender.username} → {self.receiver.username}: {self.text[:20]}"




class Alarm(models.Model):
    ALARM_TYPES = [
        ('one_time', 'One Time'),
        ('recurring', 'Recurring'),
        ('task', 'Task'),
    ]
    
    SOUND_CHOICES = [
        ('default', 'Default Sound'),
        ('chime', 'Gentle Chime'),
        ('alarm', 'Classic Alarm'),
        ('bell', 'Bell'),
        ('digital', 'Digital Beep'),
    ]
    
    RECURRENCE_PATTERNS = [
        ('none', 'No Repeat'),
        ('daily', 'Every Day'),
        ('weekly', 'Every Week'),
        ('monthly', 'Every Month'),
        ('custom', 'Custom'),
    ]
    
    DAYS_OF_WEEK = [
        ('mon', 'Monday'),
        ('tue', 'Tuesday'),
        ('wed', 'Wednesday'),
        ('thu', 'Thursday'),
        ('fri', 'Friday'),
        ('sat', 'Saturday'),
        ('sun', 'Sunday'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    alarm_time = models.DateTimeField()
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    alarm_type = models.CharField(max_length=20, choices=ALARM_TYPES, default='one_time')
    task = models.ForeignKey('Task', on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    # New fields for sound and recurrence
    sound = models.CharField(
        max_length=20, 
        choices=SOUND_CHOICES, 
        default='default'
    )
    recurrence_pattern = models.CharField(
        max_length=20, 
        choices=RECURRENCE_PATTERNS, 
        default='none'
    )
    custom_recurrence = models.JSONField(
        encoder=DjangoJSONEncoder,
        blank=True,
        null=True,
        help_text="JSON field for custom recurrence settings"
    )
    
    class Meta:
        db_table = 'myp_alarm'
    
    def __str__(self):
        return f"{self.title} - {self.alarm_time}"
    
    def get_next_occurrence(self):
        """Calculate the next occurrence based on recurrence pattern"""
        if self.recurrence_pattern == 'none':
            return self.alarm_time
        
        now = timezone.now()
        next_time = self.alarm_time
        
        while next_time < now:
            if self.recurrence_pattern == 'daily':
                next_time += timezone.timedelta(days=1)
            elif self.recurrence_pattern == 'weekly':
                next_time += timezone.timedelta(weeks=1)
            elif self.recurrence_pattern == 'monthly':
                # Add approximately one month
                next_time = next_time.replace(month=next_time.month + 1)
            elif self.recurrence_pattern == 'custom' and self.custom_recurrence:
                # Handle custom recurrence
                interval = self.custom_recurrence.get('interval', 1)
                period = self.custom_recurrence.get('period', 'days')
                
                if period == 'days':
                    next_time += timezone.timedelta(days=interval)
                elif period == 'weeks':
                    next_time += timezone.timedelta(weeks=interval)
                elif period == 'months':
                    next_time = next_time.replace(month=next_time.month + interval)
        
        return next_time
    
    def is_recurring(self):
        return self.recurrence_pattern != 'none'