"""
URL configuration for engagement_monitor project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from monitoring import views as monitoring_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', monitoring_views.dashboard, name='dashboard'),
    path('students/', include('students.urls')),
    path('monitoring/', include('monitoring.urls')),
    path('reports/', include('reports.urls')),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
