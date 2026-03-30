from django.contrib import admin
from .models import VideoSession, DetectionResult
from django.utils.html import format_html
from django.urls import reverse


@admin.register(VideoSession)
class VideoSessionAdmin(admin.ModelAdmin):
    list_display = ['title', 'status_badge', 'progress_bar', 'duration_display', 'uploaded_at', 'actions_column']
    list_filter = ['status', 'uploaded_at']
    search_fields = ['title']
    readonly_fields = ['uploaded_at', 'processed_at', 'duration_seconds', 'total_frames', 'fps', 'resolution_width', 'resolution_height', 'progress']
    list_per_page = 25
    
    fieldsets = (
        ('Session Information', {
            'fields': ('title', 'status', 'progress')
        }),
        ('Video Files', {
            'fields': ('video_file', 'processed_video')
        }),
        ('Processing Details', {
            'fields': ('uploaded_at', 'processed_at', 'error_message'),
            'classes': ('collapse',)
        }),
        ('Video Metadata', {
            'fields': ('duration_seconds', 'total_frames', 'fps', 'resolution_width', 'resolution_height'),
            'classes': ('collapse',)
        }),
        ('Settings', {
            'fields': ('process_every_n_frames',),
            'description': 'Processing optimization settings'
        }),
    )
    
    def status_badge(self, obj):
        """Display colored status badge"""
        colors = {
            'pending': '#FFA500',
            'processing': '#2196F3',
            'completed': '#4CAF50',
            'failed': '#F44336'
        }
        color = colors.get(obj.status, '#999')
        return format_html(
            '<span style="background: {}; color: white; padding: 4px 12px; border-radius: 12px; font-size: 11px; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display().upper()
        )
    status_badge.short_description = 'Status'
    
    def progress_bar(self, obj):
        """Display progress bar"""
        if obj.status == 'completed':
            progress = 100
            color = '#4CAF50'
        elif obj.status == 'failed':
            progress = obj.progress
            color = '#F44336'
        else:
            progress = obj.progress
            color = '#2196F3'
        
        return format_html(
            '<div style="width: 100px; height: 20px; background: #e0e0e0; border-radius: 10px; overflow: hidden;">'
            '<div style="width: {}%; height: 100%; background: {}; transition: width 0.3s;">'
            '<span style="font-size: 10px; color: white; padding: 0 5px;">{}%</span>'
            '</div></div>',
            progress, color, progress
        )
    progress_bar.short_description = 'Progress'
    
    def duration_display(self, obj):
        """Display formatted duration"""
        return obj.get_duration_display()
    duration_display.short_description = 'Duration'
    
    def actions_column(self, obj):
        """Display action buttons"""
        if obj.status == 'completed':
            view_url = reverse('monitoring:results', args=[obj.id])
            return format_html(
                '<a href="{}" style="background: #4CAF50; color: white; padding: 4px 8px; border-radius: 4px; text-decoration: none; font-size: 11px;">View Results</a>',
                view_url
            )
        return '-'
    actions_column.short_description = 'Actions'


@admin.register(DetectionResult)
class DetectionResultAdmin(admin.ModelAdmin):
    list_display = ['session', 'student_link', 'behavior_badge', 'timestamp_display', 'confidence_bar', 'frame_number']
    list_filter = ['behavior', 'session__title']
    search_fields = ['session__title', 'student__name', 'student__student_id']
    readonly_fields = ['session', 'student', 'timestamp', 'frame_number', 'behavior', 'confidence', 'created_at']
    list_per_page = 100
    
    fieldsets = (
        ('Detection Information', {
            'fields': ('session', 'student', 'behavior', 'confidence')
        }),
        ('Temporal Data', {
            'fields': ('timestamp', 'frame_number', 'track_id')
        }),
        ('Bounding Box', {
            'fields': ('bbox_x', 'bbox_y', 'bbox_width', 'bbox_height'),
            'classes': ('collapse',)
        }),
    )
    
    def student_link(self, obj):
        """Link to student detail"""
        if obj.student:
            return format_html('<a href="/admin/students/student/{}/">{}</a>', obj.student.id, obj.student.name)
        return 'Unidentified'
    student_link.short_description = 'Student'
    
    def behavior_badge(self, obj):
        """Display colored behavior badge"""
        colors = {
            'attentive': '#4CAF50',
            'mobile_phone': '#F44336',
            'sleeping': '#2196F3',
            'walking': '#FFA500',
            'talking': '#9C27B0',
            'distracted': '#FF5722'
        }
        color = colors.get(obj.behavior, '#999')
        return format_html(
            '<span style="background: {}; color: white; padding: 4px 12px; border-radius: 12px; font-size: 11px; font-weight: bold;">{}</span>',
            color,
            obj.get_behavior_display()
        )
    behavior_badge.short_description = 'Behavior'
    
    def timestamp_display(self, obj):
        """Display formatted timestamp"""
        minutes = int(obj.timestamp // 60)
        seconds = int(obj.timestamp % 60)
        return f"{minutes:02d}:{seconds:02d}"
    timestamp_display.short_description = 'Time'
    
    def confidence_bar(self, obj):
        """Display confidence as a bar"""
        percentage = int(obj.confidence * 100)
        color = '#4CAF50' if percentage >= 70 else '#FFA500' if percentage >= 50 else '#F44336'
        return format_html(
            '<div style="width: 80px; height: 16px; background: #e0e0e0; border-radius: 8px; overflow: hidden;">'
            '<div style="width: {}%; height: 100%; background: {};"></div>'
            '</div> <span style="font-size: 10px;">{}</span>%',
            percentage, color, percentage
        )
    confidence_bar.short_description = 'Confidence'
