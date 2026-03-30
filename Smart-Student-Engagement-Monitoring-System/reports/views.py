from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import FileResponse, HttpResponse
from .models import Report
from monitoring.models import VideoSession
import os


def reports_list(request):
    """List all generated reports"""
    reports = Report.objects.all().order_by('-generated_at')
    
    context = {
        'reports': reports
    }
    
    return render(request, 'reports/list.html', context)


def view_report(request, report_id):
    """View report details"""
    report = get_object_or_404(Report, id=report_id)
    
    # Get behavior summary
    behavior_summary = report.get_behavior_summary()
    
    context = {
        'report': report,
        'behavior_summary': behavior_summary
    }
    
    return render(request, 'reports/view.html', context)


def download_pdf(request, report_id):
    """Download PDF report"""
    report = get_object_or_404(Report, id=report_id)
    
    if not report.pdf_file:
        messages.error(request, 'PDF report not available.')
        return redirect('reports:list')
    
    return FileResponse(
        report.pdf_file.open('rb'),
        as_attachment=True,
        filename=f"engagement_report_{report.id}.pdf"
    )


def download_excel(request, report_id):
    """Download Excel report"""
    report = get_object_or_404(Report, id=report_id)
    
    if not report.excel_file:
        messages.error(request, 'Excel report not available.')
        return redirect('reports:list')
    
    return FileResponse(
        report.excel_file.open('rb'),
        as_attachment=True,
        filename=f"engagement_report_{report.id}.xlsx"
    )


def generate_report(request, session_id):
    """Generate report for a session"""
    session = get_object_or_404(VideoSession, id=session_id)
    
    if session.status != 'completed':
        messages.error(request, 'Cannot generate report for incomplete session.')
        return redirect('monitoring:results', session_id=session.id)
    
    # Check if report already exists
    if hasattr(session, 'report'):
        messages.info(request, 'Report already exists for this session.')
        return redirect('reports:view', report_id=session.report.id)
    
    # Create report
    report = Report.objects.create(session=session)
    report.calculate_statistics()
    
    # Generate PDF and Excel files
    from .utils import generate_pdf_report, generate_excel_report
    generate_pdf_report(report)
    generate_excel_report(report)
    
    messages.success(request, 'Report generated successfully!')
    
    return redirect('reports:view', report_id=report.id)
