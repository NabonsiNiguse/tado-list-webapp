# myp/utils.py

def get_team_metrics(team_members):
    """
    Calculate some metrics for a team.
    
    Args:
        team_members (list): List of user objects or dicts representing team members.
    
    Returns:
        dict: Example metrics like total members, active members.
    """
    total_members = len(team_members)
    active_members = sum(1 for member in team_members if getattr(member, 'is_active', False))
    
    return {
        'total_members': total_members,
        'active_members': active_members,
    }
import logging
import secrets
import string
from datetime import datetime, timedelta
from django.conf import settings
from django.core.mail import send_mail
from django.http import JsonResponse

# -------------------------------
# Logger Utility
# -------------------------------
def setup_logger(name='todo_logger'):
    logger = logging.getLogger(name)
    if not logger.hasHandlers():
        handler = logging.FileHandler('todo_app.log')
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    return logger

# -------------------------------
# Token Generator
# -------------------------------
def generate_token(length=12):
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

# -------------------------------
# Date & Time Helpers
# -------------------------------
def days_until(date_str, fmt='%Y-%m-%d'):
    target_date = datetime.strptime(date_str, fmt)
    delta = target_date - datetime.now()
    return delta.days

def add_days(days=1):
    return datetime.now() + timedelta(days=days)

# -------------------------------
# Email Sender
# -------------------------------
def send_notification_email(subject, message, recipient_list):
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        recipient_list,
        fail_silently=False,
    )

# -------------------------------
# JSON Response Helper
# -------------------------------
def json_response(data=None, status=200, message="Success"):
    return JsonResponse({
        "status": status,
        "message": message,
        "data": data or {}
    }, status=status)
