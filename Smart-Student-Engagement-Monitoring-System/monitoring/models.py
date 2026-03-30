from django.db import models
from students.models import Student
from django.utils import timezone


class VideoSession(models.Model):
    """Model representing a video analysis session"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    title = models.CharField(max_length=200, help_text="Session title/description")
    video_file = models.FileField(upload_to='videos/', help_text="Original uploaded video")
    processed_video = models.FileField(
        upload_to='processed/',
        blank=True,
        null=True,
        help_text="Processed video with annotations"
    )
    
    # Session status
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    progress = models.IntegerField(default=0, help_text="Processing progress percentage (0-100)")
    error_message = models.TextField(blank=True, null=True, help_text="Error details if processing failed")
    
    # Video metadata
    duration_seconds = models.IntegerField(null=True, blank=True)
    total_frames = models.IntegerField(null=True, blank=True)
    fps = models.FloatField(null=True, blank=True)
    resolution_width = models.IntegerField(null=True, blank=True)
    resolution_height = models.IntegerField(null=True, blank=True)
    
    # Session settings
    process_every_n_frames = models.IntegerField(
        default=5,
        help_text="Process every Nth frame for performance optimization"
    )
    
    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Video Session'
        verbose_name_plural = 'Video Sessions'
    
    def __str__(self):
        return f"{self.title} - {self.get_status_display()}"
    
    def get_duration_display(self):
        """Return formatted duration string"""
        if not self.duration_seconds:
            return "Unknown"
        
        minutes = int(self.duration_seconds // 60)
        seconds = int(self.duration_seconds % 60)
        return f"{minutes}m {seconds}s"
    
    def get_statistics(self):
        """Calculate session statistics"""
        from django.db.models import Count
        
        detections = self.detections.all()
        total = detections.count()
        
        if total == 0:
            return None
        
        behavior_counts = detections.values('behavior').annotate(count=Count('id'))
        
        stats = {
            'total_detections': total,
            'behaviors': {}
        }
        
        for item in behavior_counts:
            behavior = item['behavior']
            count = item['count']
            stats['behaviors'][behavior] = {
                'count': count,
                'percentage': round((count / total) * 100, 1)
            }
        
        return stats


class DetectionResult(models.Model):
    """Model representing a single detection in a video frame"""
    BEHAVIOR_CHOICES = [
        ('attentive', 'Attentive'),
        ('mobile_phone', 'Using Mobile Phone'),
        ('sleeping', 'Sleeping'),
        ('walking', 'Walking'),
        ('talking', 'Talking'),
        ('distracted', 'Distracted'),
    ]
    
    session = models.ForeignKey(
        VideoSession,
        on_delete=models.CASCADE,
        related_name='detections'
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='detections',
        help_text="Linked student (if identified)"
    )
    
    # Unknown student ID (for unregistered people)
    unknown_id = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        help_text="Unique ID for unknown students (e.g., 'Unknown-001')"
    )
    
    # Temporal information
    timestamp = models.FloatField(help_text="Time in video (seconds)")
    frame_number = models.IntegerField()
    
    # Detection information
    behavior = models.CharField(max_length=20, choices=BEHAVIOR_CHOICES)
    confidence = models.FloatField(help_text="Detection confidence score (0-1)")
    
    # Bounding box coordinates (normalized 0-1)
    bbox_x = models.FloatField(help_text="Normalized X coordinate (0-1)")
    bbox_y = models.FloatField(help_text="Normalized Y coordinate (0-1)")
    bbox_width = models.FloatField(help_text="Normalized width (0-1)")
    bbox_height = models.FloatField(help_text="Normalized height (0-1)")
    
    # Tracking information
    track_id = models.IntegerField(
        null=True,
        blank=True,
        help_text="Tracking ID for associating detections across frames"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['session', 'frame_number', 'track_id']
        verbose_name = 'Detection Result'
        verbose_name_plural = 'Detection Results'
        indexes = [
            models.Index(fields=['session', 'behavior']),
            models.Index(fields=['student', 'behavior']),
        ]
    
    def __str__(self):
        student_info = f" - {self.student.name}" if self.student else ""
        return f"{self.get_behavior_display()} @ {self.timestamp:.1f}s{student_info}"
    
    def get_bbox_absolute(self, frame_width, frame_height):
        """Convert normalized bbox to absolute pixel coordinates"""
        return {
            'x': int(self.bbox_x * frame_width),
            'y': int(self.bbox_y * frame_height),
            'width': int(self.bbox_width * frame_width),
            'height': int(self.bbox_height * frame_height),
        }
