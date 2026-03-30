from django.urls import path
from . import views

app_name = 'monitoring'

urlpatterns = [
    path('upload/', views.upload_video, name='upload'),
    path('processing/<int:session_id>/', views.processing_status, name='processing'),
    path('results/<int:session_id>/', views.view_results, name='results'),
    path('ajax/progress/<int:session_id>/', views.get_progress, name='get_progress'),
    
    # Live monitoring endpoints
    path('live/', views.live_monitor, name='live_monitor'),
    path('live/feed/', views.video_feed, name='video_feed'),
    path('live/stats/', views.live_stats, name='live_stats'),
]
