# urls.py
from django.urls import path, include
from django.contrib import admin
from . import views 



urlpatterns = [
     path('admin/', admin.site.urls),
     

    # Root / Home page
    path('', views.home, name='home'),# root URL as homepage
    path('task/', views.task_list, name='task_list'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('add/', views.add_task, name='add_task'),
    path('edit/<int:task_id>/', views.edit_task, name='edit_task'),
    path('delete/<int:task_id>/', views.delete_task, name='delete_task'),
    path('toggle/<int:pk>/', views.toggle_task, name='toggle_task'),
    path('rate/<int:task_id>/', views.rate_task, name='rate_task'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('performance/<int:user_id>/', views.user_performance, name='user_performance'),
    path('chat/', views.chat_list, name='chat_list'),
    path('chat/<int:user_id>/', views.chat_detail, name='chat_detail'),
    path('live-stream/', views.LiveStream, name='live_stream'),
    path('live-stream/events/', views.live_stream_view, name='live_stream_view'),
    path('settings/', views.settings_view, name='settings_view'),
    path("calendar/", views.task_calendar, name="task_calendar"),
    path('upload/', views.file_upload, name='file_upload'),
    path('notifications/', views.all_notifications, name='all_notifications'),
    path('profile/', views.profile, name='profile'),
    path('team-members/', views.team_members, name='team_members'),
    path('roles-permissions/', views.roles_permissions, name='roles_permissions'),
    path('team-analytics/', views.team_analytics, name='team_analytics'),
    
    
path('notifications/task-reminders/', views.task_reminders, name='task_reminders'),
path('notifications/event-alerts/', views.event_alerts, name='event_alerts'),
path('notifications/custom-alarms/', views.custom_alarms, name='custom_alarms'),
path('tasks/my-tasks/', views.my_tasks, name='my_tasks'),
path('tasks/team-tasks/', views.team_tasks, name='team_tasks'),
path('tasks/recycle-bin/', views.recycle_bin, name='recycle_bin'),
path('notifications/empty-recycle-bin/', views.empty_recycle_bin, name='empty_recycle_bin'),
    
    path('notifications/mark-as-read/<int:notification_id>/', views.mark_as_read, name='mark_as_read'),
    path('notifications/mark-all-read/', views.mark_all_read, name='mark_all_read'),
    path('notifications/delete/<int:notification_id>/', views.delete_notification, name='delete_notification'),
    path('notifications/restore/<int:item_id>/', views.restore_item, name='restore_item'),
   
    path('teams/<int:team_id>/members/', views.team_members, name='team_members'),
    path("projects/", views.project_list, name="project_list"),
    path("documents/", views.document_list, name="document_list"),
    
    
     # Projects
    path('projects/', views.project_list, name='project_list'),
    path('projects/create/', views.create_project, name='create_project'),
    path('projects/<int:project_id>/', views.project_detail, name='project_detail'),

  # Alarm URLs
    path('alarms/', views.alarm_list, name='alarm_list'),
    path('alarms/create/', views.alarm_create, name='alarm_create'),
    path('alarms/task/<int:task_id>/', views.set_task_alarm, name='set_task_alarm'),
    path('alarms/<int:alarm_id>/', views.alarm_detail, name='alarm_detail'),
    path('alarms/<int:alarm_id>/edit/', views.alarm_edit, name='alarm_edit'),
    path('alarms/<int:alarm_id>/delete/', views.alarm_delete, name='alarm_delete'),
    path('alarms/<int:alarm_id>/toggle/', views.alarm_toggle, name='alarm_toggle'),
    path('alarms/upcoming/', views.upcoming_alarms, name='upcoming_alarms'),
    path('dashboard/alarms/', views.dashboard_alarms, name='dashboard_alarms'),
   path('alarms/<int:alarm_id>/toggle/', views.alarm_toggle, name='alarm_toggle'),
   path('documents/', views.document_list, name='document_list'),
   
    # ...
    path('oauth/', include('social_django.urls', namespace='social')),
      path('live-events/', views.live_stream_view, name='live_events'),
    path('event/<int:event_id>/', views.event_detail_view, name='event_detail'),
    path('event/create/', views.create_event_view, name='create_events'),
    path('event/like/', views.like_event, name='like_event'),
    path('event/share/', views.share_event, name='share_event'),
    path('teams/', views.teams_list, name='team_list'),  # ✅ name must match
    path('create/teams/', views.create_team, name='create_team'),


]  

