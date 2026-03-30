import os
from django.conf import settings
from django.core.files.base import ContentFile
import pandas as pd
from weasyprint import HTML
from django.template.loader import render_to_string
import io

def generate_pdf_report(report):
    """Generate PDF report uses WeasyPrint"""
    try:
        # Render HTML template with context
        context = {
            'report': report,
            'session': report.session,
            'behavior_summary': report.get_behavior_summary(),
        }
        html_string = render_to_string('reports/pdf_template.html', context)
        
        # Generate PDF
        html = HTML(string=html_string)
        pdf_bytes = html.write_pdf()
        
        # Save to file
        filename = f"engagement_report_{report.id}.pdf"
        report.pdf_file.save(filename, ContentFile(pdf_bytes), save=False)
        report.save()
        
        return True
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return False

def generate_excel_report(report):
    """Generate Excel report using pandas/xlsxwriter"""
    try:
        session = report.session
        detections = session.detections.all()
        
        # Create buffer
        output = io.BytesIO()
        
        # Create Excel writer
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            # Sheet 1: Summary
            summary_data = {
                'Metric': ['Session Title', 'Date', 'Duration', 'Total Frames', 'Engagement Score'],
                'Value': [
                    session.title,
                    session.uploaded_at.strftime('%Y-%m-%d %H:%M'),
                    session.get_duration_display(),
                    session.total_frames,
                    f"{report.engagement_score}%"
                ]
            }
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
            
            # Sheet 2: Student Stats
            student_stats = []
            # Calculate stats manually or reuse logic
            # For simplicity, let's aggregate detections
            from django.db.models import Count
            
            # Known students
            known = detections.filter(student__isnull=False).values(
                'student__name', 'behavior'
            ).annotate(count=Count('id'))
            
            for item in known:
                student_stats.append({
                    'Student': item['student__name'],
                    'Type': 'Registered',
                    'Behavior': item['behavior'],
                    'Count': item['count']
                })
                
            # Unknown students
            unknown = detections.filter(unknown_id__isnull=False).values(
                'unknown_id', 'behavior'
            ).annotate(count=Count('id'))
            
            for item in unknown:
                student_stats.append({
                    'Student': item['unknown_id'],
                    'Type': 'Unknown',
                    'Behavior': item['behavior'],
                    'Count': item['count']
                })
                
            if student_stats:
                pd.DataFrame(student_stats).to_excel(writer, sheet_name='Student Analysis', index=False)
            
            # Sheet 3: Timeline (Detections)
            detection_data = detections.values('timestamp', 'behavior', 'confidence', 'unknown_id', 'student__name')
            timeline_df = pd.DataFrame(list(detection_data))
            if not timeline_df.empty:
                timeline_df['Student'] = timeline_df['student__name'].fillna(timeline_df['unknown_id'])
                timeline_df = timeline_df[['timestamp', 'Student', 'behavior', 'confidence']]
                timeline_df.to_excel(writer, sheet_name='Timeline', index=False)
                
        # Save to file
        output.seek(0)
        filename = f"engagement_report_{report.id}.xlsx"
        report.excel_file.save(filename, ContentFile(output.read()), save=False)
        report.save()
        
        return True
    except Exception as e:
        print(f"Error generating Excel: {e}")
        return False
