def site_settings(request):
    from django.conf import settings
    return {
        'SITE_NAME': 'Task Manager Pro',
        'SUPPORT_EMAIL': 'support@taskmanager.com',
        'DEBUG': settings.DEBUG,
    }