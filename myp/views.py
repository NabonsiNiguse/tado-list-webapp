from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash,  get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods, require_POST
from django.utils.translation import gettext as _
from django.utils import timezone
from django.db.models import Avg, Count, Q, Case, When, IntegerField
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.core.files.base import ContentFile
from django.utils.timezone import now
import datetime, json, base64
from datetime import timedelta
from django import forms
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.safestring import mark_safe
from .forms import EventForm

# Forms
from .forms import FileUploadForm, RegisterForm, TaskForm, AlarmForm
from django.contrib.auth.forms import PasswordChangeForm

# Models
from myp.models import (
    Notification,
    Task,
    TaskRating,
    Message,
    TeamActivity,
    LiveStream,
    Event,
    RecycleBinItem,
    Team,
    Project,
    Document,
    Role,
    TeamMember,
    Alarm,
    User,
)
# Utilities
from .utils import get_team_metrics
User = get_user_model()


# -----------------------------
# Auth
# -----------------------------
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.utils.translation import gettext as _
from django.core.exceptions import ValidationError
import re

def home(request):
    if request.user.is_authenticated:
        return redirect('task_list')
    return render(request, 'myp/home.html')

def register(request):
    if request.user.is_authenticated:
        return redirect('task_list')
    
    if request.method == 'POST':
        # Get form data
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        terms = request.POST.get('terms')
        
        # Validation
        errors = []
        
        # Check if passwords match
        if password1 != password2:
            errors.append(_('Passwords do not match.'))
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            errors.append(_('Username already exists.'))
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            errors.append(_('Email already registered.'))
        
        # Password strength validation
        if len(password1) < 8:
            errors.append(_('Password must be at least 8 characters long.'))
        if not re.search(r'[A-Z]', password1):
            errors.append(_('Password must contain at least one uppercase letter.'))
        if not re.search(r'[a-z]', password1):
            errors.append(_('Password must contain at least one lowercase letter.'))
        if not re.search(r'[0-9]', password1):
            errors.append(_('Password must contain at least one number.'))
        
        # Check terms agreement
        if not terms:
            errors.append(_('You must agree to the terms and conditions.'))
        
        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            try:
                # Create user
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password1,
                    first_name=first_name,
                    last_name=last_name
                )
                
                # Auto login after registration
                user = authenticate(request, username=username, password=password1)
                if user is not None:
                    login(request, user)
                    messages.success(request, _('Account created successfully! Welcome to Task Manager!'))
                    return redirect('task_list')
                
            except Exception as e:
                messages.error(request, _('An error occurred during registration. Please try again.'))
    
    return render(request, 'myp/register.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('task_list')
    
    if request.method == 'POST':
        username_or_email = request.POST.get('username')
        password = request.POST.get('password')
        
        # Authenticate using username or email
        user = None
        
        # First try to authenticate with username
        user = authenticate(request, username=username_or_email, password=password)
        
        # If that fails, try to find user by email and authenticate
        if user is None:
            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass
        
        if user is not None:
            login(request, user)
            messages.success(request, _('Welcome back!'))
            return redirect('task_list')
        else:
            messages.error(request, _('Invalid username/email or password.'))
    
    return render(request, 'myp/login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, _('You have been logged out successfully.'))
    return redirect('home')

@login_required
def task_list(request):
    # Your task list logic here
    return render(request, 'myp/task_list.html')

# -----------------------------
# Task CRUD
# =========================
@login_required
def task_list(request):
    flt = request.GET.get('filter', 'all')
    sort_by = request.GET.get('sort', 'due_date')
    
    # Get tasks where user is either creator or assignee
    tasks = Task.objects.filter(
        Q(created_by=request.user) | Q(assigned_to=request.user)
    ).distinct().annotate(
        avg_rating=Avg('ratings__stars'),
        rating_count=Count('ratings')
    )

    if flt == 'completed':
        tasks = tasks.filter(complete=True)
    elif flt == 'incomplete':
        tasks = tasks.filter(complete=False)

    # Sorting
    if sort_by == 'priority':
        tasks = tasks.annotate(
            priority_order=Case(
                When(priority='urgent', then=0),
                When(priority='high', then=1),
                When(priority='medium', then=2),
                When(priority='low', then=3),
                output_field=IntegerField()
            )
        ).order_by('priority_order')
    elif sort_by == 'due_date':
        tasks = tasks.order_by("due_date")
    elif sort_by == 'created_at':
        tasks = tasks.order_by("-created_at")

    context = {'tasks': tasks, 'filter': flt, 'sort': sort_by}
    return render(request, 'myp/task_list.html', context)

@login_required
@require_http_methods(['GET', 'POST'])
def add_task(request):
    if request.method == 'POST':
        form = TaskForm(request.POST, request.FILES)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user

            # Handle voice note Base64
            voice_data = request.POST.get('voice_note_data')
            if voice_data:
                format, audio_str = voice_data.split(';base64,')
                ext = format.split('/')[-1]
                task.voice_note.save(f"voice_{task.title}.{ext}", ContentFile(base64.b64decode(audio_str)), save=False)

            task.save()
            form.save_m2m()
            return redirect('task_list')
    else:
        form = TaskForm()
    return render(request, 'myp/add_task.html', {'form': form})

@login_required
@require_http_methods(['GET', 'POST'])
def edit_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, created_by=request.user)
    
    if request.method == "POST":
        form = TaskForm(request.POST, request.FILES, instance=task)
        if form.is_valid():
            # Handle attachment removal
            if 'remove_attachment' in request.POST and request.POST['remove_attachment'] == 'true':
                if task.attachment:
                    task.attachment.delete()
                    task.attachment = None
            
            # Handle voice note removal
            if 'remove_voice_note' in request.POST and request.POST['remove_voice_note'] == 'true':
                if task.voice_note:
                    task.voice_note.delete()
                    task.voice_note = None
            
            form.save()
            messages.success(request, _('Task updated.'))
            return redirect("task_list")
        else:
            messages.error(request, _('Please fix the errors below.'))
    else:
        form = TaskForm(instance=task)
    
    return render(request, "myp/edit_task.html", {"form": form, "task": task})

@login_required
@require_http_methods(['GET', 'POST'])  # Allow both GET and POST
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, created_by=request.user)
    
    if request.method == 'POST':
        # Delete associated files
        if task.attachment:
            task.attachment.delete()
        if task.voice_note:
            task.voice_note.delete()
        task.delete()
        messages.success(request, _('Task deleted successfully.'))
        return redirect('task_list')
    else:
        # If it's a GET request, show confirmation page
        return render(request, 'myp/delete_task.html', {'task': task})

@login_required
@require_http_methods(['POST'])
def toggle_task(request, pk):
    task = get_object_or_404(Task, id=pk)
    # Check if user has permission (either creator or assignee)
    if task.created_by != request.user and request.user not in task.assigned_to.all():
        messages.error(request, _('You do not have permission to modify this task.'))
        return redirect("task_list")
    
    task.complete = not task.complete
    task.save()
    return redirect("task_list")

# -----------------------------
# Team Task Rating System
# -----------------------------
@login_required
@require_http_methods(["POST"])
def rate_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    
    # Prevent users from rating their own tasks
    if task.created_by == request.user:
        messages.error(request, _('You cannot rate your own task.'))
        return redirect("task_list")
    
    stars = int(request.POST.get("stars", 1))
    comment = request.POST.get("comment", "")

    stars = max(1, min(stars, 5))

    # Create or update rating
    rating, created = TaskRating.objects.update_or_create(
        task=task,
        user=request.user,
        defaults={"stars": stars, "comment": comment},
    )

    if created:
        messages.success(request, _(f"You rated {task.created_by.username}'s task: {task.title}"))
    else:
        messages.success(request, _(f"Your rating for {task.created_by.username}'s task was updated."))

    return redirect("task_list")


@login_required
def dashboard(request):
    user = request.user
    today = timezone.now().date()

    # ----- Projects -----
    projects = Project.objects.filter(
        Q(created_by=user) | Q(teams_m2m__members=user)
    ).distinct()

    active_projects_count = projects.filter(status='active').count() if hasattr(Project, 'status') else projects.count()
    completed_projects_count = projects.filter(status='completed').count() if hasattr(Project, 'status') else 0

    # Count all users for team_members_count
    team_members_count = User.objects.count()

    # ----- Tasks -----
    user_tasks = Task.objects.filter(Q(created_by=user) | Q(assigned_to=user)).distinct()
    total_tasks = user_tasks.count()
    completed_tasks = user_tasks.filter(complete=True).count()
    incomplete_tasks = total_tasks - completed_tasks
    due_today_tasks = user_tasks.filter(due_date__date=today)

    # ----- Priority distribution -----
    priority_distribution = {
        'urgent': user_tasks.filter(priority='urgent').count(),
        'high': user_tasks.filter(priority='high').count(),
        'medium': user_tasks.filter(priority='medium').count(),
        'low': user_tasks.filter(priority='low').count(),
    }

    # ----- Ratings -----
    received_ratings = TaskRating.objects.filter(task__created_by=user)
    avg_rating_received = received_ratings.aggregate(Avg('stars'))['stars__avg'] or 0
    rating_count_received = received_ratings.count()

    given_ratings = TaskRating.objects.filter(user=user)
    avg_rating_given = given_ratings.aggregate(Avg('stars'))['stars__avg'] or 0
    rating_count_given = given_ratings.count()

    # ----- Team Activity -----
    team_activities = TeamActivity.objects.order_by('-created_at')[:10]

    # ----- Notifications -----
    notifications = Notification.objects.filter(user=user, read=False)[:5]

    # ----- Upcoming deadlines -----
    upcoming_tasks = user_tasks.filter(due_date__gte=timezone.now()).order_by('due_date')[:5]

    # ----- Users for collaboration -----
    team_users = User.objects.exclude(id=user.id)

    # ----- Daily performance (last 7 days) -----
    daily_data = []
    for i in range(7):
        day = today - timedelta(days=i)
        count = Task.objects.filter(due_date__date=day, complete=True).count()
        daily_data.append({'date': day.strftime('%Y-%m-%d'), 'completed': count})
    daily_data.reverse()

    # ----- Weekly performance (last 4 weeks) -----
    weekly_data = []
    for i in range(4):
        start_week = today - timedelta(days=today.weekday() + i*7)
        end_week = start_week + timedelta(days=6)
        count = Task.objects.filter(due_date__date__range=(start_week, end_week), complete=True).count()
        weekly_data.append({'week': f'{start_week.strftime("%Y-%m-%d")} - {end_week.strftime("%Y-%m-%d")}', 'completed': count})
    weekly_data.reverse()

    # ----- Task summary cards -----
    task_stats = [
        {
            "label": "Tasks Due Today",
            "value": due_today_tasks.count(),
            "bg_class": "bg-info",
            "text_class": "text-info",
            "icon": "bi bi-calendar-day"
        },
        {
            "label": "Completed Tasks",
            "value": completed_tasks,
            "bg_class": "bg-success",
            "text_class": "text-success",
            "icon": "bi bi-check-circle"
        },
        {
            "label": "Pending Tasks",
            "value": incomplete_tasks,
            "bg_class": "bg-warning",
            "text_class": "text-warning",
            "icon": "bi bi-hourglass-split"
        },
        {
            "label": "Urgent Tasks",
            "value": priority_distribution["urgent"],
            "bg_class": "bg-danger",
            "text_class": "text-danger",
            "icon": "bi bi-exclamation-triangle"
        },
    ]

    context = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "incomplete_tasks": incomplete_tasks,
        "due_today_tasks": due_today_tasks,
        "priority_distribution": priority_distribution,
        "avg_rating_received": round(avg_rating_received, 1),
        "rating_count_received": rating_count_received,
        "avg_rating_given": round(avg_rating_given, 1),
        "rating_count_given": rating_count_given,
        "team_activities": team_activities,
        "notifications": notifications,
        "upcoming_tasks": upcoming_tasks,
        "team_users": team_users,
        "daily_json": json.dumps(daily_data),
        "weekly_json": json.dumps(weekly_data),
        "projects": projects,
        "active_projects_count": active_projects_count,
        "completed_projects_count": completed_projects_count,
        "team_members_count": team_members_count,
        "user": user,
        "task_stats": task_stats,   # 👈 add this
    }

    return render(request, 'myp/dashboard/dashboard.html', context)


@login_required
def project_list(request):
    """Projects list page"""
    projects = Project.objects.filter(Q(created_by=request.user) | Q(team_members=request.user)).distinct()
    active_projects_count = projects.filter(status='active').count()
    completed_projects_count = projects.filter(status='completed').count()
    team_members_count = User.objects.count()
    
    context = {
        'projects': projects,
        'active_projects_count': active_projects_count,
        'completed_projects_count': completed_projects_count,
        'team_members_count': team_members_count,
        'page_title': 'Projects',
    }
    return render(request, 'myp/projects/project_list.html', context)

@login_required
def project_detail(request, project_id):
    """Project detail page"""
    project = get_object_or_404(Project, id=project_id)
    
    # Check if user has access to this project
    if request.user != project.created_by and request.user not in project.team_members.all():
        messages.error(request, "You don't have access to this project.")
        return redirect('project_list')
    
    # Get project tasks
    project_tasks = Task.objects.filter(project=project)
    
    context = {
        'project': project,
        'project_tasks': project_tasks,
        'page_title': project.name,
    }
    return render(request, 'myp/projects/project_detail.html', context)

@login_required
def create_project(request):
    """Create new project"""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        status = request.POST.get('status', 'planning')
        
        if name:
            project = Project.objects.create(
                name=name,
                description=description,
                status=status,
                created_by=request.user
            )
            messages.success(request, f'Project "{name}" created successfully!')
            return redirect('project_detail', project_id=project.id)
        else:
            messages.error(request, 'Project name is required.')
    
    return render(request, 'myp/projects/create_project.html', {'page_title': 'Create Project'})
# User Performance View
# -----------------------------
# views.py
def user_performance(request):
    # Example data (replace with your real queryset/data)
    daily_data = {"2025-09-20": 3, "2025-09-21": 5}
    weekly_data = {"Week 37": 12, "Week 38": 18}
    rating_counts = {1: 2, 2: 1, 3: 5, 4: 8, 5: 10}

    context = {
        "daily_json": mark_safe(json.dumps(daily_data)),
        "weekly_json": mark_safe(json.dumps(weekly_data)),
        "rating_counts_json": mark_safe(json.dumps(rating_counts)),
    }

    return render(request, "myp/user_performance.html", context)
# -----------------------------
# Chat Views
# -----------------------------
@login_required
def chat_list(request):
    users = User.objects.exclude(id=request.user.id)
    return render(request, "myp/chat_list.html", {"users": users})

@login_required
def chat_detail(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    messages_qs = Message.objects.filter(
        Q(sender=request.user, receiver=other_user) |
        Q(sender=other_user, receiver=request.user)
    ).order_by("timestamp")

    # Mark unread as read
    messages_qs.filter(receiver=request.user, read=False).update(read=True)

    if request.method == "POST":
        text = request.POST.get("text")
        if text.strip():
            Message.objects.create(sender=request.user, receiver=other_user, text=text)
            return redirect("chat_detail", user_id=other_user.id)

    return render(request, "myp/chat_detail.html", {
        "other_user": other_user,
        "messages": messages_qs,
    })

# -----------------------------
# Settings
# -----------------------------
@login_required
def settings_view(request):
    """
    Handle user settings: profile update, password change, language & theme preferences.
    """
    user = request.user
    message = ""

    if request.method == "POST":
        # Update profile info
        username = request.POST.get("username", user.username)
        email = request.POST.get("email", user.email)
        user.username = username
        user.email = email
        user.save()
        message = "Profile updated successfully."

        # Change password if provided
        new_password = request.POST.get("password")
        if new_password:
            form = PasswordChangeForm(user, request.POST)
            if form.is_valid():
                form.save()
                update_session_auth_hash(request, form.user)
                message = "Password changed successfully."

        # Save language & theme preferences (optional)
        language = request.POST.get("language", "en")
        theme = request.POST.get("theme", "light")
        # Store in session or user profile as needed
        request.session['language'] = language
        request.session['theme'] = theme

    else:
        language = request.session.get('language', 'en')
        theme = request.session.get('theme', 'light')

    context = {
        "user": user,
        "message": message,
        "language": language,
        "theme": theme,
    }
    return render(request, "myp/settings.html", context)

# -----------------------------
# Live Stream
# -----------------------------

# myp/views.py






@login_required
def live_stream_view(request):
    events = Event.objects.all().order_by('-start_time')
    current_time = timezone.now()

    # Update event statuses based on current time
    for event in events:
        if event.start_time <= current_time <= event.end_time and event.status != 'Live':
            event.status = 'Live'
            event.save()
        elif current_time > event.end_time and event.status != 'Ended':
            event.status = 'Ended'
            event.save()

    # Filter events by category if provided
    active_category = request.GET.get('category', 'All')
    if active_category != 'All':
        events = events.filter(category=active_category)

    # Get user's liked events (for demonstration, we'll use session)
    user_liked_events = request.session.get('liked_events', [])

    categories = ['All'] + [cat[0] for cat in Event.CATEGORY_CHOICES]

    context = {
        'live_events': events,
        'user_liked_events': user_liked_events,
        'categories': categories,
        'active_category': active_category,
    }
    return render(request, 'myp/livestream.html', context)

@login_required
def event_detail_view(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    user_liked_events = request.session.get('liked_events', [])
    event.user_has_liked = event.id in user_liked_events

    # For demonstration, we'll use a fixed list of related events
    related_events = Event.objects.exclude(id=event_id).filter(category=event.category)[:2]

    # For chat messages, we might have a separate model. For now, we'll use a fixed list.
    chat_messages = []  # This would be from a Chat model in a real app

    context = {
        'event': event,
        'user': request.user,
        'current_time': timezone.now(),
        'related_events': related_events,
        'chat_messages': chat_messages,
    }
    return render(request, 'myp/event.html', context)

@login_required
def create_event_view(request):
    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.host = request.user
            event.save()
            return redirect('live_events')
    else:
        form = EventForm()
    return render(request, 'myp/create_event.html', {'form': form})

@require_POST
@login_required
def like_event(request):
    try:
        data = json.loads(request.body)
        event_id = data.get('event_id')
        action = data.get('action')  # 'like' or 'unlike'

        # Get current liked events from session
        liked_events = request.session.get('liked_events', [])

        if action == 'like' and event_id not in liked_events:
            liked_events.append(event_id)
            # Update the event's like count in the database
            event = Event.objects.get(id=event_id)
            event.likes += 1
            event.save()
        elif action == 'unlike' and event_id in liked_events:
            liked_events.remove(event_id)
            event = Event.objects.get(id=event_id)
            event.likes -= 1
            event.save()

        request.session['liked_events'] = liked_events
        request.session.modified = True

        return JsonResponse({'status': 'success', 'action': action, 'likes': event.likes})

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
@login_required
def share_event(request):
    try:
        data = json.loads(request.body)
        event_id = data.get('event_id')
        share_type = data.get('share_type')  # 'link', 'email', etc.

        event = Event.objects.get(id=event_id)
        event.shares += 1
        event.save()

        return JsonResponse({
            'status': 'success', 
            'message': f'Event shared via {share_type}',
            'share_url': f'/event/{event_id}/',
            'shares': event.shares
        })

    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)})

@login_required
def task_calendar(request):
    tasks = Task.objects.all()
    tasks_list = []

    for t in tasks:
        if not t.due_date:
            continue
        status = 'completed' if getattr(t, 'completed_at', None) else 'pending'
        tasks_list.append({
            'id': t.id,
            'title': t.title,
            'due_date': t.due_date.strftime('%Y-%m-%d'),
            'description': t.description or "",
            'priority': t.priority,
            'status': status,
            'link': t.get_absolute_url() if hasattr(t, 'get_absolute_url') else '#'
        })

    priorities = [('urgent', 'Urgent'), ('high', 'High'), ('medium', 'Medium'), ('low', 'Low')]

    context = {
        'tasks_json': json.dumps(tasks_list),
        'priorities': priorities
    }

    return render(request, 'myp/tasks/calendar.html', context)






@login_required
def file_upload(request):
    if request.method == 'POST':
        form = FileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('dashboard')  # redirect after successful upload
    else:
        form = FileUploadForm()
    return render(request, 'myp/dashboard/file_upload.html', {'form': form})

    # 🟢 Complete Task
@login_required
def complete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.is_completed = True
    task.completed_at = timezone.now()
    task.save()
    messages.success(request, "🎉 Task marked as completed!")
    return redirect("dashboard") 
 


# views.py


# views.py
@login_required
def all_notifications(request):
    """Main notifications dashboard"""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    unread_count = notifications.filter(read=False).count()
    
    context = {
        'notifications': notifications,
        'unread_count': unread_count,
        'page_title': 'All Notifications',
    }
    return render(request, 'myp/notifications/all_notifications.html', context)

@login_required
def task_reminders(request):
    """Task reminders page"""
    today = timezone.now().date()

    upcoming_tasks = Task.objects.filter(
        assigned_to=request.user,
        complete=False,
        due_date__gte=today
    ).order_by('due_date')[:5]
    
    overdue_tasks = Task.objects.filter(
        assigned_to=request.user,
        complete=False,
        due_date__lt=today
    ).order_by('due_date')
    
    task_notifications = Notification.objects.filter(
        user=request.user,
        notification_type='task'
    ).order_by('-created_at')
    
    context = {
        'upcoming_tasks': upcoming_tasks,
        'overdue_tasks': overdue_tasks,
        'notifications': task_notifications,
        'page_title': 'Task Reminders',
    }
    return render(request, 'myp/notifications/task_reminders.html', context)

@login_required
def event_alerts(request):
    """Event alerts page"""
    # Get upcoming events
    today = timezone.now()
    upcoming_events = Event.objects.filter(
    participants=request.user,
    start_time__gte=today
).order_by('start_time')[:10]
    
    # Get event-related notifications - using notification_type instead of category
    event_notifications = Notification.objects.filter(
        user=request.user,
        notification_type='event'  # Changed from category to notification_type
    ).order_by('-created_at')
    
    context = {
        'upcoming_events': upcoming_events,
        'notifications': event_notifications,
        'page_title': 'Event Alerts',
    }
    return render(request, 'myp/notifications/event_alerts.html', context)

@login_required
def custom_alarms(request):
    """Custom alarms page"""
    alarm_notifications = Notification.objects.filter(
        user=request.user,
        notification_type='alarm'
    ).order_by('-created_at')
    
    
    context = {
        'notifications': alarm_notifications,
        'page_title': 'Custom Alarms',
    }
    # This should match your file location
    return render(request, 'myp/alarms/custom_alarms.html', context)

@login_required
def mark_as_read(request, notification_id):
    """Mark a notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.read = True  # Changed from is_read to read
    notification.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    return redirect(request.META.get('HTTP_REFERER', 'all_notifications'))

@login_required
def mark_all_read(request):
    """Mark all notifications as read"""
    Notification.objects.filter(user=request.user, read=False).update(read=True)  # Changed from is_read to read
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    return redirect('all_notifications')


@login_required
def profile(request):
    user = request.user
    # Example additional data
    stats = {
        'completed_tasks': user.task_set.filter(status='completed').count() if hasattr(user, 'task_set') else 0,
        'pending_tasks': user.task_set.filter(status='pending').count() if hasattr(user, 'task_set') else 0,
        'avg_rating': 4.5  # Replace with real calculation if available
    }
    return render(request, 'myp/profile.html', {'user': user, 'stats': stats})


 # a helper function to calculate analytics

# Team Members

# Roles & Permissions
def roles_permissions(request):
    roles = Role.objects.all()  # adjust if your model differs
    return render(request, 'myp/roles_permissions.html', {'roles': roles})

# Team Analytics
def team_analytics(request):
    team_members = TeamMember.objects.all()  # or filter by project/team
    analytics = get_team_metrics(team_members)  # ✅ pass the argument
    return render(request, 'myp/team_analytics.html', {'analytics': analytics})


@login_required
def delete_notification(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    return redirect('all_notifications')




@login_required
def restore_item(request, item_id):
    """
    Restore an item from the recycle bin.
    """
    item = get_object_or_404(RecycleBinItem, id=item_id, user=request.user)
    item.restored = True
    item.save()

    messages.success(request, f"✅ {item.name} has been restored successfully.")
    return redirect('all_notifications')

@login_required
def my_tasks(request):
    """My Tasks page"""
    # Get tasks assigned to current user
    my_tasks = Task.objects.filter(
        assigned_to=request.user,
        complete=False
    ).order_by('due_date')
    
    context = {
        'tasks': my_tasks,
        'page_title': 'My Tasks',
    }
    return render(request, 'myp/tasks/my_tasks.html', context)

@login_required
def team_tasks(request):
    """Team Tasks page"""
    # Get all incomplete tasks (for team view)
    team_tasks = Task.objects.filter(
        complete=False
    ).order_by('due_date')
    
    context = {
        'tasks': team_tasks,
        'page_title': 'Team Tasks',
    }
    return render(request, 'myp/tasks/team_tasks.html', context)
@login_required
def recycle_bin(request):
    """Recycle Bin page"""
    # Get completed tasks - using the 'complete' boolean field instead of 'completed_at'
    completed_tasks = Task.objects.filter(
        assigned_to=request.user,
        complete=True
    ).order_by('-created_at')  # Use created_at instead of completed_at
    
    context = {
        'completed_tasks': completed_tasks,
        'page_title': 'Recycle Bin',
    }
    return render(request, 'myp/tasks/recycle_bin.html', context)
@login_required
def empty_recycle_bin(request):
    """Empty recycle bin by deleting all completed tasks"""
    if request.method == 'POST':
        # Delete all completed tasks for the current user
        Task.objects.filter(assigned_to=request.user, complete=True).delete()
        messages.success(request, 'Recycle bin has been emptied.')
    
    return redirect('recycle_bin')

def teams_list(request):
    teams = Team.objects.prefetch_related('members', 'projects').all()
    
    # Total members across all teams (unique users)
    total_members = User.objects.count()  # Total users in system
    total_projects = Project.objects.count()  # Total projects
    all_users = User.objects.all()  # For modal dropdown

    context = {
        'teams': teams,
        'total_members': total_members,
        'total_projects': total_projects,
        'all_users': all_users,
    }
    return render(request, 'myp/teams/team_list.html', context)


def team_members(request, team_id):
    team = get_object_or_404(Team, id=team_id)
    members = team.members.all()  # Assuming ManyToManyField to User

    # Prepare member data for template
    team_members = []
    for m in members:
        team_members.append({
            "name": m.get_full_name() or m.username,
            "email": m.email,
            "role": getattr(m, "role", "member"),  # if you have a role field
            "role_name": getattr(m, "role", "Member").capitalize(),
            "role_color": "primary" if getattr(m, "role", "member") == "admin" else "secondary",
            "status": "active" if m.is_active else "inactive",
            "status_color": "success" if m.is_active else "danger",
            "department": getattr(m, "department", "-"),
            "last_activity": m.last_login,
            "profile": getattr(m, "profile", None),  # if you have a profile model for avatar
        })

    context = {
        "team": team,
        "team_members": team_members,
        "active_members": members.filter(is_active=True).count(),
        "pending_invites": 0,  # Adjust if you track invites
        "teams_count": request.user.teams.count(),  # total teams user belongs to
    }
    return render(request, "myp/team_members.html", context)
def project_list(request):
    projects = Project.objects.all()
    return render(request, "myp/dashboard/project_list.html", {"projects": projects})

def document_list(request):
    documents = Document.objects.all()
    return render(request, "myp/dashboard/document_list.html", {"documents": documents})
    
def home(request):
    return render(request, 'myp/base.html') 
    
 # List alarms





# Alarm-related views
@login_required
def alarm_list(request):
    """List all alarms for the current user"""
    alarms = Alarm.objects.filter(user=request.user).order_by('alarm_time')
    
    # Calculate stats for the template
    active_count = alarms.filter(is_active=True).count()
    upcoming_count = alarms.filter(is_active=True, alarm_time__gte=timezone.now()).count()
    task_alarms_count = alarms.filter(alarm_type='task').count()
    
    return render(request, 'myp/alarms/alarm_list.html', {
        'alarms': alarms,
        'active_count': active_count,
        'upcoming_count': upcoming_count,
        'task_alarms_count': task_alarms_count
    })

@login_required
def alarm_detail(request, alarm_id):
    """View details of a specific alarm"""
    alarm = get_object_or_404(Alarm, id=alarm_id, user=request.user)
    return render(request, 'myp/alarms/alarm_detail.html', {'alarm': alarm})

@login_required
def alarm_create(request):
    """Create a new alarm"""
    if request.method == 'POST':
        form = AlarmForm(request.POST)
        if form.is_valid():
            alarm = form.save(commit=False)
            alarm.user = request.user
            alarm.save()
            messages.success(request, 'Alarm created successfully!')
            return redirect('alarm_list')
    else:
        form = AlarmForm()
    
    return render(request, 'myp/alarms/alarm_form.html', {'form': form, 'title': 'Create Alarm'})

@login_required
def alarm_edit(request, alarm_id):
    """Edit an existing alarm"""
    alarm = get_object_or_404(Alarm, id=alarm_id, user=request.user)
    
    if request.method == 'POST':
        form = AlarmForm(request.POST, instance=alarm)
        if form.is_valid():
            form.save()
            messages.success(request, 'Alarm updated successfully!')
            return redirect('alarm_list')
    else:
        form = AlarmForm(instance=alarm)
    
    return render(request, 'myp/alarms/alarm_form.html', {'form': form, 'title': 'Edit Alarm'})

@login_required
def alarm_delete(request, alarm_id):
    """Delete an alarm"""
    alarm = get_object_or_404(Alarm, id=alarm_id, user=request.user)
    
    if request.method == 'POST':
        alarm.delete()
        messages.success(request, 'Alarm deleted successfully!')
        return redirect('alarm_list')
    
    return render(request, 'myp/alarms/alarm_confirm_delete.html', {'alarm': alarm})

@login_required
def alarm_toggle(request, alarm_id):
    """Toggle alarm active status"""
    alarm = get_object_or_404(Alarm, id=alarm_id, user=request.user)
    alarm.is_active = not alarm.is_active
    alarm.save()
    
    return JsonResponse({
        'status': 'success',
        'is_active': alarm.is_active,
        'message': f'Alarm {"activated" if alarm.is_active else "deactivated"} successfully!'
    })

@login_required
def upcoming_alarms(request):
    """Get upcoming alarms (API endpoint)"""
    now = timezone.now()
    alarms = Alarm.objects.filter(
        user=request.user, 
        alarm_time__gte=now,
        is_active=True
    ).order_by('alarm_time')[:10]
    
    alarm_list = []
    for alarm in alarms:
        alarm_list.append({
            'id': alarm.id,
            'title': alarm.title,
            'alarm_time': alarm.alarm_time.isoformat(),
            'type': alarm.alarm_type,
        })
    
    return JsonResponse({'alarms': alarm_list})

@login_required
def dashboard_alarms(request):
    """Display upcoming and recent alarms for the logged-in user on the dashboard."""
    now = timezone.now()

    # Upcoming alarms (future alarms)
    upcoming_alarms = (
        Alarm.objects.filter(user=request.user, alarm_time__gte=now, is_active=True)
        .order_by('alarm_time')[:5]
    )

    # Recent alarms (past alarms)
    recent_alarms = (
        Alarm.objects.filter(user=request.user, alarm_time__lt=now)
        .order_by('-alarm_time')[:5]
    )

    context = {
        'upcoming_alarms': upcoming_alarms,
        'recent_alarms': recent_alarms
    }

    return render(request, 'myp/alarms/dashboard_alarms.html', context)

@login_required
def set_task_alarm(request, task_id):
    """Set an alarm for a specific task"""
    task = get_object_or_404(Task, id=task_id, user=request.user)
    
    if request.method == 'POST':
        form = AlarmForm(request.POST)
        if form.is_valid():
            alarm = form.save(commit=False)
            alarm.user = request.user
            alarm.task = task
            alarm.alarm_type = 'task'
            alarm.save()
            messages.success(request, 'Task alarm set successfully!')
            return redirect('task_detail', task_id=task.id)
    else:
        # Pre-fill form with task information
        initial = {
            'title': f'Reminder: {task.title}',
            'alarm_time': task.due_date if task.due_date else timezone.now() + timezone.timedelta(hours=24)
        }
        form = AlarmForm(initial=initial)
    
    return render(request, 'myp/alarms/alarm_form.html', {
        'form': form, 
        'title': f'Set Alarm for Task: {task.title}',
        'task': task
    })
def create_team(request):
    if request.method == "POST":
        name = request.POST.get('name')
        description = request.POST.get('description')
        members_ids = request.POST.getlist('members')
        members = User.objects.filter(id__in=members_ids)

        team = Team.objects.create(name=name, description=description)
        team.members.set(members)
        team.save()

        return redirect('teams_list')