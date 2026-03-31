from django import template

register = template.Library()

@register.filter
def filter_has_ratings(tasks):
    """Return only tasks that have ratings."""
    return [task for task in tasks if getattr(task, "avg_rating", None)]

@register.filter
def avg_rating(tasks):
    """Return average rating of tasks."""
    ratings = [task.avg_rating for task in tasks if getattr(task, "avg_rating", None)]
    return sum(ratings) / len(ratings) if ratings else None

@register.filter
def multiply(value, arg):
    """Multiply a number by an argument (used for space saved)."""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0
@register.filter
def filter_completed(tasks):
    """Return only completed tasks."""
    return [task for task in tasks if getattr(task, "is_completed", False)]
@register.filter
def avg_completion_time(tasks):
    """Return the average completion time in days for a list of tasks."""
    completed_tasks = [t for t in tasks if getattr(t, "is_completed", False)]
    if not completed_tasks:
        return 0
    total_days = sum(
        (t.updated_at - t.created_at).total_seconds() / 86400  # seconds in a day
        for t in completed_tasks
    )
    return round(total_days / len(completed_tasks), 1)
@register.filter
def filter_pending(tasks):
    return tasks.filter(complete=False)

# Division filter
@register.filter
def divide(value, arg):
    try:
        return value / arg if arg else 0
    except (ValueError, ZeroDivisionError, TypeError):
        return 0

# Multiplication filter
@register.filter
def multiply(value, arg):
    try:
        return value * arg
    except (ValueError, TypeError):
        return 0 

@register.filter
def get_item(dictionary, key):
    try:
        return dictionary.get(key, 0)
    except (AttributeError, TypeError):
        return 0 

@register.filter
def unread_counts(user, messages_dict):
     if user and user.id in messages_dict:
         return messages_dict[user.id] 
     return 0
    
