from django.contrib import admin
from .models import Report
from django.utils.html import format_html
from django.urls import reverse


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['session_title', 'generated_at', 'engagement_score_badge', 'total_students', 'report_actions']
    list_filter = ['generated_at']
    search_fields = ['session__title']
    readonly_fields = ['session', 'generated_at', 'total_students', 'attentive_count', 'mobile_count', 
                       'sleeping_count', 'walking_count', 'talking_count', 'distracted_count',
                       'avg_engagement_score', 'total_detections', 'unique_students_identified']
    list_per_page = 25
    
    fieldsets = (
        ('Report Information', {
            'fields': ('session', 'generated_at')
        }),
        ('Generated Files', {
            'fields': ('pdf_file', 'excel_file')
        }),
        ('Statistics Summary', {
            'fields': ('total_students', 'unique_students_identified', 'total_detections', 'avg_engagement_score')
        }),
        ('Behavior Counts', {
            'fields': ('attentive_count', 'mobile_count', 'sleeping_count', 'walking_count', 'talking_count', 'distracted_count'),
            'classes': ('collapse',)
        }),
    )
    
    def session_title(self, obj):
        """Display session title"""
        return obj.session.title
    session_title.short_description = 'Session'
    
    def engagement_score_badge(self, obj):
        """Display engagement score as colored badge"""
        score = round(obj.avg_engagement_score, 1)
        if score >= 70:
            color = '#4CAF50'
        elif score >= 50:
            color = '#FFA500'
        else:
            color = '#F44336'
        
        return format_html(
            '<span style="background: {}; color: white; padding: 4px 12px; border-radius: 12px; font-size: 11px; font-weight: bold;">{}</span>%',
            color,
            score
        )
    engagement_score_badge.short_description = 'Engagement Score'
    
    def report_actions(self, obj):
        """Display download buttons"""
        buttons = []
        
        if obj.pdf_file:
            buttons.append(
                f'<a href="{obj.pdf_file.url}" target="_blank" style="background: #F44336; color: white; padding: 4px 8px; border-radius: 4px; text-decoration: none; font-size: 10px; margin-right: 4px;">📄 PDF</a>'
            )
        
        if obj.excel_file:
            buttons.append(
                f'<a href="{obj.excel_file.url}" target="_blank" style="background: #4CAF50; color: white; padding: 4px 8px; border-radius: 4px; text-decoration: none; font-size: 10px;">📊 Excel</a>'
            )
        
        if buttons:
            return format_html(''.join(buttons))
        return '-'
    report_actions.short_description = 'Downloads'
