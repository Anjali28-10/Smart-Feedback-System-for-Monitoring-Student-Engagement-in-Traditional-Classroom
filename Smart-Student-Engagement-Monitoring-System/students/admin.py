from django.contrib import admin
from .models import Student
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['student_id', 'name', 'email', 'photo_thumbnail', 'seating_position', 'is_active', 'enrollment_date']
    list_filter = ['is_active', 'enrollment_date', 'usual_seat_row']
    search_fields = ['student_id', 'name', 'email']
    readonly_fields = ['photo_preview', 'enrollment_date', 'created_at', 'updated_at']
    list_per_page = 50
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('student_id', 'name', 'email', 'is_active')
        }),
        ('Photo', {
            'fields': ('photo', 'photo_preview'),
           'description': 'Upload student photo for better identification'
        }),
        ('Seating Position', {
            'fields': ('usual_seat_row', 'usual_seat_column'),
            'description': 'Optional: Set usual seating position for automatic identification',
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('enrollment_date', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def photo_thumbnail(self, obj):
        """Display small photo thumbnail in list view"""
        if obj.photo:
            return format_html(
                '<img src="{}" width="40" height="40" style="object-fit: cover; border-radius: 50%;" />',
                obj.photo.url
            )
        return format_html('<div style="width: 40px; height: 40px; background: #e0e0e0; border-radius: 50%; display: flex; align-items: center; justify-content: center;">👤</div>')
    photo_thumbnail.short_description = 'Photo'
    
    def photo_preview(self, obj):
        """Display larger photo preview in detail view"""
        if obj.photo:
            return format_html(
                '<img src="{}" width="200" height="200" style="object-fit: cover; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);" />',
                obj.photo.url
            )
        return "No photo uploaded"
    photo_preview.short_description = 'Photo Preview'
    
    def seating_position(self, obj):
        """Display seating position"""
        if obj.usual_seat_row and obj.usual_seat_column:
            return f"Row {obj.usual_seat_row}, Col {obj.usual_seat_column}"
        return "-"
    seating_position.short_description = 'Seat'
    
    actions = ['activate_students', 'deactivate_students']
    
    def activate_students(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} students activated successfully.')
    activate_students.short_description = 'Activate selected students'
    
    def deactivate_students(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} students deactivated successfully.')
    deactivate_students.short_description = 'Deactivate selected students'


# Customize admin site headers
admin.site.site_header = "Student Engagement Monitor - Administration"
admin.site.site_title = "Engagement Monitor Admin"
admin.site.index_title = "Welcome to Student Engagement Monitoring System"
