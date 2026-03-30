from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, FileResponse
from .models import Student


def student_list(request):
    """List all students"""
    students = Student.objects.filter(is_active=True).order_by('student_id')
    
    context = {
        'students': students
    }
    
    return render(request, 'students/list.html', context)


def student_detail(request, pk):
    """Student detail view with engagement history"""
    student = get_object_or_404(Student, pk=pk)
    
    # Get engagement summary
    engagement_summary = student.get_engagement_summary()
    
    # Get recent detections
    recent_detections = student.detections.all().order_by('-created_at')[:50]
    
    context = {
        'student': student,
        'engagement_summary': engagement_summary,
        'recent_detections': recent_detections
    }
    
    return render(request, 'students/detail.html', context)
