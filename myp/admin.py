from django.contrib import admin
from .models import Task
from .models import Alarm

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('id', 'created_by', 'title', 'created_at', 'priority', 'complete')
    list_filter = ('priority', 'complete', 'created_at')
    search_fields = ('title', 'description')



class AlarmAdmin(admin.ModelAdmin):
    list_display = ['title', 'alarm_time', 'user', 'is_active', 'alarm_type', 'sound', 'recurrence_pattern']
    list_filter = ['is_active', 'alarm_type', 'sound', 'recurrence_pattern']  # Remove 'is_recurring'
    search_fields = ['title', 'description']
    readonly_fields = ['created_at', 'updated_at']

admin.site.register(Alarm, AlarmAdmin)