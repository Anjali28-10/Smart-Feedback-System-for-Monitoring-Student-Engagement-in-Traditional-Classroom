from django.db import models
from django.core.validators import RegexValidator


class Student(models.Model):
    """Model representing a student in the system"""
    student_id = models.CharField(
        max_length=20,
        unique=True,
        help_text="Unique student identification number"
    )
    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    enrollment_date = models.DateField(auto_now_add=True)
    photo = models.ImageField(
        upload_to='students/',
        blank=True,
        null=True,
        help_text="Student photo for identification"
    )
    
    # For seating position mapping (optional but helpful for tracking)
    usual_seat_row = models.IntegerField(
        null=True,
        blank=True,
        help_text="Typical row number where student sits"
    )
    usual_seat_column = models.IntegerField(
        null=True,
        blank=True,
        help_text="Typical column number where student sits"
    )
    
    # Additional fields
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['student_id']
        verbose_name = 'Student'
        verbose_name_plural = 'Students'
    
    def __str__(self):
        return f"{self.student_id} - {self.name}"
    
    def get_engagement_summary(self):
        """Get summary of this student's engagement across all sessions"""
        from monitoring.models import DetectionResult
        detections = DetectionResult.objects.filter(student=self)
        total = detections.count()
        
        if total == 0:
            return None
        
        summary = {}
        for behavior in ['attentive', 'mobile_phone', 'sleeping', 'walking', 'talking', 'distracted']:
            count = detections.filter(behavior=behavior).count()
            summary[behavior] = {
                'count': count,
                'percentage': round((count / total) * 100, 1)
            }
        
        return summary
