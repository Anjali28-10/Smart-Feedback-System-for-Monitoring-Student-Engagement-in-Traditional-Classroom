from django.db import models
from monitoring.models import VideoSession


class Report(models.Model):
    """Model representing a generated report for a video session"""
    session = models.OneToOneField(
        VideoSession,
        on_delete=models.CASCADE,
        related_name='report'
    )
    generated_at = models.DateTimeField(auto_now_add=True)
    pdf_file = models.FileField(upload_to='reports/pdf/', blank=True, null=True)
    excel_file = models.FileField(upload_to='reports/excel/', blank=True, null=True)
    
    # Summary statistics (cached for quick access)
    total_students = models.IntegerField(default=0)
    attentive_count = models.IntegerField(default=0)
    mobile_count = models.IntegerField(default=0)
    sleeping_count = models.IntegerField(default=0)
    walking_count = models.IntegerField(default=0)
    talking_count = models.IntegerField(default=0)
    distracted_count = models.IntegerField(default=0)
    
    # Average metrics
    avg_engagement_score = models.FloatField(
        default=0.0,
        help_text="Overall engagement score (0-100)"
    )
    
    # Report metadata
    total_detections = models.IntegerField(default=0)
    unique_students_identified = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-generated_at']
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
    
    def __str__(self):
        return f"Report for {self.session.title} - {self.generated_at.strftime('%Y-%m-%d %H:%M')}"
    
    def calculate_statistics(self):
        """Calculate and update statistics from session detections"""
        from django.db.models import Count, Q
        
        detections = self.session.detections.all()
        self.total_detections = detections.count()
        
        # Count unique students
        self.unique_students_identified = detections.filter(
            student__isnull=False
        ).values('student').distinct().count()
        
        # Count behaviors
        behavior_counts = detections.values('behavior').annotate(count=Count('id'))
        
        for item in behavior_counts:
            behavior = item['behavior']
            count = item['count']
            
            if behavior == 'attentive':
                self.attentive_count = count
            elif behavior == 'mobile_phone':
                self.mobile_count = count
            elif behavior == 'sleeping':
                self.sleeping_count = count
            elif behavior == 'walking':
                self.walking_count = count
            elif behavior == 'talking':
                self.talking_count = count
            elif behavior == 'distracted':
                self.distracted_count = count
        
        # Calculate engagement score
        total = self.total_detections
        if total > 0:
            engaged = self.attentive_count
            disengaged = (self.mobile_count + self.sleeping_count + 
                         self.walking_count + self.talking_count + self.distracted_count)
            self.avg_engagement_score = (engaged / total) * 100
        else:
            self.avg_engagement_score = 0.0
        
        self.save()
    
    def get_behavior_summary(self):
        """Get formatted behavior summary for display"""
        total = self.total_detections
        if total == 0:
            return {}
        
        return {
            'attentive': {
                'count': self.attentive_count,
                'percentage': round((self.attentive_count / total) * 100, 1)
            },
            'mobile_phone': {
                'count': self.mobile_count,
                'percentage': round((self.mobile_count / total) * 100, 1)
            },
            'sleeping': {
                'count': self.sleeping_count,
                'percentage': round((self.sleeping_count / total) * 100, 1)
            },
            'walking': {
                'count': self.walking_count,
                'percentage': round((self.walking_count / total) * 100, 1)
            },
            'talking': {
                'count': self.talking_count,
                'percentage': round((self.talking_count / total) * 100, 1)
            },
            'distracted': {
                'count': self.distracted_count,
                'percentage': round((self.distracted_count / total) * 100, 1)
            },
        }
