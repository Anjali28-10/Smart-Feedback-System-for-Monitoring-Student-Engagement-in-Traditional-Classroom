from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.http import require_http_methods
from .models import VideoSession, DetectionResult
from reports.models import Report
from students.models import Student
from django.db.models import Count, Q
from django.utils import timezone
from .live_stream import LiveDetector
import json
import time
import cv2
import os
from django.conf import settings


from .video_detector import VideoDetector

def process_video(session_id):
    """Background task to process video and detect student behavior"""
    try:
        session = VideoSession.objects.get(id=session_id)
        video_path = session.video_file.path
        
        # Update status to processing
        session.status = 'processing'
        session.progress = 0
        session.save()
        
        # Initialize Detector
        detector = VideoDetector()
        
        # Open video file
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise Exception("Could not open video file")
        
        # Get video properties
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps if fps > 0 else 0
        
        # Update session metadata
        session.total_frames = total_frames
        session.fps = fps
        session.resolution_width = width
        session.resolution_height = height
        session.duration_seconds = int(duration)
        session.save()
        
        # Prepare Processed Video Output
        processed_dir = os.path.join(settings.MEDIA_ROOT, 'processed')
        os.makedirs(processed_dir, exist_ok=True)
        processed_filename = f"processed_session_{session.id}.mp4"
        processed_path = os.path.join(processed_dir, processed_filename)
        
        # Initialize Video Writer
        # FourCC code for MP4 (avc1 or mp4v)
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(processed_path, fourcc, fps, (width, height))
        
        # Process every Nth frame
        frame_count = 0
        processed_frames = 0
        frames_to_process = total_frames // session.process_every_n_frames
        
        # Clear existing detections if any (for re-processing)
        session.detections.all().delete()
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process every Nth frame
            if frame_count % session.process_every_n_frames == 0:
                timestamp = frame_count / fps
                
                # Run Detection
                detections = detector.process_frame(frame, frame_count)
                
                # Draw detections on frame
                annotated_frame = detector.draw_detections(frame.copy(), detections)
                
                # Write frame to video
                out.write(annotated_frame)
                
                # Save results to DB
                for det in detections:
                    DetectionResult.objects.create(
                        session=session,
                        student=None, # Logic to link actual student would go here if face rec existed
                        unknown_id=det['unknown_id'],
                        behavior=det['behavior'],
                        confidence=det['confidence'],
                        timestamp=timestamp,
                        frame_number=frame_count,
                        bbox_x=det['bbox']['x'],
                        bbox_y=det['bbox']['y'],
                        bbox_width=det['bbox']['width'],
                        bbox_height=det['bbox']['height']
                    )
                
                processed_frames += 1
                
                # Update progress
                if frames_to_process > 0:
                    progress = int((processed_frames / frames_to_process) * 100)
                    if progress != session.progress:
                        session.progress = min(progress, 99)
                        session.save()
            
            frame_count += 1
        
        cap.release()
        out.release()
        
        # Save processed video to model
        from django.core.files import File
        with open(processed_path, 'rb') as f:
            session.processed_video.save(processed_filename, File(f), save=False)
        
        # Clean up temp file
        if os.path.exists(processed_path):
            os.remove(processed_path)
        
        # Mark as completed
        session.status = 'completed'
        session.progress = 100
        session.processed_at = timezone.now()
        session.save()
        
    except Exception as e:
        print(f"Error processing video: {e}")
        # Handle errors
        try:
            session = VideoSession.objects.get(id=session_id)
            session.status = 'failed'
            session.error_message = str(e)
            session.save()
        except:
            pass


def dashboard(request):
    """Main dashboard view with statistics and recent sessions"""
    # Get all sessions
    sessions = VideoSession.objects.all().order_by('-uploaded_at')[:10]
    completed_sessions = VideoSession.objects.filter(status='completed')
    
    # Calculate overall statistics
    total_sessions = VideoSession.objects.count()
    processing_sessions = VideoSession.objects.filter(status='processing').count()
    completed_sessions_count = completed_sessions.count()
    
    # Get overall detection statistics
    all_detections = DetectionResult.objects.all()
    total_detections = all_detections.count()
    
    behavior_stats = {}
    if total_detections > 0:
        behavior_counts = all_detections.values('behavior').annotate(count=Count('id'))
        
        for item in behavior_counts:
            behavior = item['behavior']
            count = item['count']
            percentage = (count / total_detections) * 100
            behavior_stats[behavior] = {
                'count': count,
                'percentage': round(percentage, 1)
            }
    
    # Calculate engagement score
    attentive_count = behavior_stats.get('attentive', {}).get('count', 0)
    engagement_score = round((attentive_count / total_detections * 100), 1) if total_detections > 0 else 0
    
    # Get students count
    total_students = Student.objects.filter(is_active=True).count()
    
    context = {
        'sessions': sessions,
        'total_sessions': total_sessions,
        'processing_sessions': processing_sessions,
        'completed_sessions': completed_sessions_count,
        'total_students': total_students,
        'total_detections': total_detections,
        'behavior_stats': behavior_stats,
        'engagement_score': engagement_score,
        'attentive_count': behavior_stats.get('attentive', {}).get('count', 0),
        'mobile_count': behavior_stats.get('mobile_phone', {}).get('count', 0),
        'sleeping_count': behavior_stats.get('sleeping', {}).get('count', 0),
        'distracted_count': (
            behavior_stats.get('walking', {}).get('count', 0) +
            behavior_stats.get('talking', {}).get('count', 0) +
            behavior_stats.get('distracted', {}).get('count', 0)
        ),
    }
    
    return render(request, 'dashboard.html', context)


def upload_video(request):
    """Video upload view"""
    if request.method == 'POST':
        title = request.POST.get('title')
        video_file = request.FILES.get('video_file')
        
        if not title or not video_file:
            messages.error(request, 'Please provide both title and video file.')
            return render(request, 'upload.html')
        
        # Validate file size (max 500MB)
        if video_file.size > 524288000:
            messages.error(request, 'File size exceeds 500MB limit.')
            return render(request, 'upload.html')
        
        # Validate file type
        allowed_extensions = ['.mp4', '.avi', '.mov', '.mkv']
        import os
        file_ext = os.path.splitext(video_file.name)[1].lower()
        
        if file_ext not in allowed_extensions:
            messages.error(request, f'Invalid file type. Allowed: {", ".join(allowed_extensions)}')
            return render(request, 'upload.html')
        
        # Create session
        session = VideoSession.objects.create(
            title=title,
            video_file=video_file,
            status='pending'
        )
        
        messages.success(request, f'Video "{title}" uploaded successfully!')
        
        # Trigger background processing
        from threading import Thread
        thread = Thread(target=process_video, args=(session.id,))
        thread.daemon = True
        thread.start()
        
        return redirect('monitoring:processing', session_id=session.id)
    
    return render(request, 'upload.html')


def processing_status(request, session_id):
    """Processing status view"""
    session = get_object_or_404(VideoSession, id=session_id)
    
    context = {
        'session': session
    }
    
    return render(request, 'processing.html', context)


def get_progress(request, session_id):
    """AJAX endpoint to get processing progress"""
    session = get_object_or_404(VideoSession, id=session_id)
    
    data = {
        'status': session.status,
        'progress': session.progress,
        'error_message': session.error_message or ''
    }
    
    return JsonResponse(data)


def view_results(request, session_id):
    """View analysis results"""
    session = get_object_or_404(VideoSession, id=session_id)
    
    if session.status != 'completed':
        messages.warning(request, 'Video processing is not yet complete.')
        return redirect('monitoring:processing', session_id=session.id)
    
    # Get detections
    detections = session.detections.all()
    total_detections = detections.count()
    
    # Calculate statistics
    behavior_stats = {}
    if total_detections > 0:
        behavior_counts = detections.values('behavior').annotate(count=Count('id'))
        
        for item in behavior_counts:
            behavior = item['behavior']
            count = item['count']
            percentage = (count / total_detections) * 100
            behavior_stats[behavior] = {
                'count': count,
                'percentage': round(percentage, 1)
            }
    
    # Unknown Student Breakdown
    unknown_stats = []
    # Group by unknown_id
    unknown_groups = detections.values('unknown_id').annotate(total=Count('id')).order_by('unknown_id')
    
    for group in unknown_groups:
        uid = group['unknown_id']
        if not uid: continue
        
        uid_detections = detections.filter(unknown_id=uid)
        uid_behaviors = uid_detections.values('behavior').annotate(count=Count('id'))
        
        behaviors = {item['behavior']: item['count'] for item in uid_behaviors}
        
        unknown_stats.append({
            'id': uid,
            'total_detections': group['total'],
            'behaviors': behaviors,
            'attentive': behaviors.get('attentive', 0),
            'mobile_phone': behaviors.get('mobile_phone', 0),
            'sleeping': behaviors.get('sleeping', 0),
            'walking': behaviors.get('walking', 0),
            'talking': behaviors.get('talking', 0),
            'distracted': behaviors.get('distracted', 0),
        })
        
    # Timeline data for chart (sample every 30 seconds)
    timeline_data = []
    if session.duration_seconds:
        interval = 30  # seconds
        num_intervals = int(session.duration_seconds / interval) + 1
        
        for i in range(num_intervals):
            start_time = i * interval
            end_time = (i + 1) * interval
            
            interval_detections = detections.filter(
                timestamp__gte=start_time,
                timestamp__lt=end_time
            )
            
            total = interval_detections.count()
            attentive = interval_detections.filter(behavior='attentive').count()
            
            engagement = (attentive / total * 100) if total > 0 else 0
            
            timeline_data.append({
                'time': f"{int(start_time//60):02d}:{int(start_time%60):02d}",
                'engagement': round(engagement, 1)
            })
    
    context = {
        'session': session,
        'total_detections': total_detections,
        'behavior_stats': behavior_stats,
        'unknown_stats': unknown_stats,
        'timeline_data': json.dumps(timeline_data),
        'has_report': hasattr(session, 'report')
    }
    
    return render(request, 'results.html', context)


# Global detector instance for live streaming
_live_detector = None

def live_monitor(request):
    """Live monitoring dashboard view"""
    return render(request, 'live_monitor.html')


def video_feed(request):
    """Streaming video feed endpoint"""
    global _live_detector
    
    def generate():
        global _live_detector
        
        # Initialize detector if not already running
        if _live_detector is None:
            _live_detector = LiveDetector(camera_source=0)  # 0 = webcam
            _live_detector.start()
        
        try:
            while True:
                frame = _live_detector.get_frame()
                if frame is not None:
                    # Encode frame as JPEG
                    ret, jpeg = cv2.imencode('.jpg', frame, 
                                            [cv2.IMWRITE_JPEG_QUALITY, 85])
                    if ret:
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + 
                               jpeg.tobytes() + b'\r\n')
                time.sleep(0.033)  # ~30 FPS
        except GeneratorExit:
            # Client disconnected
            pass
    
    return StreamingHttpResponse(
        generate(),
        content_type='multipart/x-mixed-replace; boundary=frame'
    )


def live_stats(request):
    """AJAX endpoint for live detection statistics"""
    global _live_detector
    
    if _live_detector is None:
        return JsonResponse({
            'stats': {
                'attentive': 0,
                'mobile_phone': 0,
                'sleeping': 0,
                'walking': 0,
                'talking': 0,
                'distracted': 0
            },
            'alerts': []
        })
    
    data = _live_detector.get_stats()
    return JsonResponse(data)
