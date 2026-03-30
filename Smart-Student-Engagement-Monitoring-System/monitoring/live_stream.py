"""
Live video streaming and real-time behavior detection module with YOLOv8 and MediaPipe
"""
import cv2
import time
import numpy as np
from threading import Thread, Lock
from collections import deque
from ultralytics import YOLO

# Try to import MediaPipe, but make it optional
try:
    import mediapipe.python.solutions.pose as mp_pose
    import mediapipe.python.solutions.drawing_utils as mp_drawing
    import mediapipe.python.solutions.drawing_styles as mp_drawing_styles
    MEDIAPIPE_AVAILABLE = True
except ImportError as e:
    print(f"MediaPipe not available: {e}")
    MEDIAPIPE_AVAILABLE = False
    mp_pose = None


class LiveDetector:
    """Handles live video streaming and real-time student behavior detection using ML models"""
    
    def __init__(self, camera_source=0):
        """
        Initialize live detector with YOLOv8 and MediaPipe
        
        Args:
            camera_source: Camera source - 0 for webcam, or RTSP URL for IP camera
        """
        self.camera_source = camera_source
        self.cap = None
        self.frame = None
        self.lock = Lock()
        self.running = False
        self.detection_thread = None
        
        # Initialize YOLOv8 model
        print("Loading YOLOv8 model...")
        self.yolo_model = YOLO('yolov8n.pt')  # Nano model for speed
        
        # Initialize MediaPipe Pose (if available)
        self.pose = None
        if MEDIAPIPE_AVAILABLE and mp_pose:
            try:
                self.pose = mp_pose.Pose(
                    static_image_mode=False,
                    model_complexity=1,
                    enable_segmentation=False,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5
                )
                print("MediaPipe Pose initialized successfully!")
            except Exception as e:
                print(f"Failed to initialize MediaPipe Pose: {e}")
                self.pose = None
        else:
            print("MediaPipe not available - using YOLOv8 only for detection")
        
        # Detection statistics
        self.stats = {
            'attentive': 0,
            'mobile_phone': 0,
            'sleeping': 0,
            'walking': 0,
            'talking': 0,
            'distracted': 0
        }
        self.alerts = deque(maxlen=10)  # Keep last 10 alerts
        
        # Previous frame for motion detection
        self.prev_frame = None
        
    def start(self):
        """Start video capture and detection thread"""
        if self.running:
            return
            
        self.cap = cv2.VideoCapture(self.camera_source)
        if not self.cap.isOpened():
            raise Exception(f"Failed to open camera source: {self.camera_source}")
        
        # Set camera properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        self.running = True
        self.detection_thread = Thread(target=self._capture_loop, daemon=True)
        self.detection_thread.start()
        print("Live detector started successfully!")
        
    def stop(self):
        """Stop video capture and detection"""
        self.running = False
        if self.detection_thread:
            self.detection_thread.join(timeout=2)
        if self.cap:
            self.cap.release()
        if hasattr(self, 'pose'):
            self.pose.close()
        self.frame = None
        
    def _capture_loop(self):
        """Main capture and detection loop (runs in background thread)"""
        frame_count = 0
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.1)
                continue
            
            # Process frame with detection (every 2nd frame for performance)
            if frame_count % 2 == 0:
                processed_frame = self._process_frame(frame)
            else:
                processed_frame = frame
            
            with self.lock:
                self.frame = processed_frame
            
            frame_count += 1
            time.sleep(0.033)  # ~30 FPS
    
    def _process_frame(self, frame):
        """
        Process frame with YOLOv8 and MediaPipe detection
        
        Args:
            frame: Input video frame
            
        Returns:
            Processed frame with detection overlays
        """
        # Run YOLOv8 detection
        results = self.yolo_model(frame, verbose=False, conf=0.5)
        
        # Extract detections
        persons = []
        phones = []
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                
                # Person detection (class 0)
                if cls == 0:
                    persons.append({
                        'bbox': (int(x1), int(y1), int(x2), int(y2)),
                        'conf': conf
                    })
                
                # Cell phone detection (class 67)
                elif cls == 67:
                    phones.append({
                        'bbox': (int(x1), int(y1), int(x2), int(y2)),
                        'conf': conf
                    })
        
        # Process each detected person
        for person in persons:
            x1, y1, x2, y2 = person['bbox']
            
            # Extract person ROI
            person_roi = frame[y1:y2, x1:x2]
            
            if person_roi.size == 0:
                continue
            
            # Run MediaPipe Pose on person ROI (if available)
            pose_results = None
            if self.pose is not None:
                rgb_roi = cv2.cvtColor(person_roi, cv2.COLOR_BGR2RGB)
                pose_results = self.pose.process(rgb_roi)
            
            # Classify behavior
            behavior = self._classify_behavior(person, phones, pose_results, frame.shape)
            
            # Update stats
            self.stats[behavior] += 1
            
            # Draw bounding box and label
            self._draw_detection(frame, person['bbox'], behavior, person['conf'])
            
            # Draw pose landmarks if detected
            if pose_results.pose_landmarks:
                # Adjust landmarks to frame coordinates
                self._draw_pose_landmarks(frame, pose_results.pose_landmarks, x1, y1, x2, y2)
            
            # Generate alerts for concerning behaviors
            if behavior in ['mobile_phone', 'sleeping']:
                alert_msg = f"Alert: {behavior.replace('_', ' ').title()} detected"
                if not self.alerts or self.alerts[-1] != alert_msg:
                    self.alerts.append(alert_msg)
        
        # Draw detected phones
        for phone in phones:
            x1, y1, x2, y2 = phone['bbox']
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
            cv2.putText(frame, "Phone", (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        # Add statistics overlay
        self._draw_stats_overlay(frame)
        
        self.prev_frame = frame.copy()
        return frame
    
    def _classify_behavior(self, person, phones, pose_results, frame_shape):
        """
        Classify person behavior based on detections
        
        Args:
            person: Person detection dict
            phones: List of phone detections
            pose_results: MediaPipe pose results
            frame_shape: Frame dimensions
            
        Returns:
            Behavior classification string
        """
        x1, y1, x2, y2 = person['bbox']
        
        # Check for mobile phone near person
        for phone in phones:
            px1, py1, px2, py2 = phone['bbox']
            # Check if phone bbox overlaps with person bbox
            if self._boxes_overlap((x1, y1, x2, y2), (px1, py1, px2, py2)):
                return 'mobile_phone'
        
        # Analyze pose if available
        if pose_results and pose_results.pose_landmarks:
            landmarks = pose_results.pose_landmarks.landmark
            
            # Get key landmarks
            nose = landmarks[0]
            left_shoulder = landmarks[11]
            right_shoulder = landmarks[12]
            left_ear = landmarks[7]
            right_ear = landmarks[8]
            
            # Calculate head tilt (sleeping detection)
            if nose.visibility > 0.5:
                # Head angle relative to shoulders
                shoulder_y = (left_shoulder.y + right_shoulder.y) / 2
                head_tilt = nose.y - shoulder_y
                
                # If head is significantly lower than shoulders, might be sleeping
                if head_tilt > 0.15:  # Threshold for head down
                    return 'sleeping'
            
            # Check if person is facing forward (attentive)
            # Head is upright and centered
            if nose.visibility > 0.5 and left_ear.visibility > 0.5 and right_ear.visibility > 0.5:
                # Calculate symmetry (facing camera)
                ear_diff = abs(left_ear.x - right_ear.x)
                
                if ear_diff < 0.2 and head_tilt < 0.05:  # Facing forward and upright
                    return 'attentive'
        
        # Check for motion (walking)
        if self.prev_frame is not None:
            # Simple motion detection
            try:
                person_roi = self.prev_frame[y1:y2, x1:x2]
                current_roi = self.prev_frame[y1:y2, x1:x2]
                
                if person_roi.size > 0 and current_roi.size > 0:
                    diff = cv2.absdiff(person_roi, current_roi)
                    motion = np.mean(diff)
                    
                    if motion > 15:  # Motion threshold
                        return 'walking'
            except:
                pass
        
        # Default to distracted if no other behavior detected
        return 'distracted'
    
    def _boxes_overlap(self, box1, box2):
        """Check if two bounding boxes overlap"""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        # Check for no overlap conditions
        if x2_1 < x1_2 or x2_2 < x1_1:
            return False
        if y2_1 < y1_2 or y2_2 < y1_1:
            return False
        
        return True
    
    def _draw_detection(self, frame, bbox, behavior, confidence):
        """Draw bounding box and label for detection"""
        x1, y1, x2, y2 = bbox
        
        # Color based on behavior
        colors = {
            'attentive': (0, 255, 0),      # Green
            'mobile_phone': (0, 0, 255),   # Red
            'sleeping': (255, 0, 0),       # Blue
            'distracted': (0, 165, 255),   # Orange
            'walking': (255, 255, 0),      # Cyan
            'talking': (255, 0, 255)       # Magenta
        }
        color = colors.get(behavior, (255, 255, 255))
        
        # Draw bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        
        # Draw label with background
        label = f"{behavior.replace('_', ' ').title()} ({confidence:.2f})"
        label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        cv2.rectangle(frame, (x1, y1 - label_size[1] - 10), 
                     (x1 + label_size[0], y1), color, -1)
        cv2.putText(frame, label, (x1, y1 - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    def _draw_pose_landmarks(self, frame, landmarks, x1, y1, x2, y2):
        """Draw MediaPipe pose landmarks on person ROI"""
        h, w = y2 - y1, x2 - x1
        
        # Draw key points
        for idx, landmark in enumerate(landmarks.landmark):
            if landmark.visibility > 0.5:
                cx = int(x1 + landmark.x * w)
                cy = int(y1 + landmark.y * h)
                cv2.circle(frame, (cx, cy), 3, (0, 255, 255), -1)
    
    def _draw_stats_overlay(self, frame):
        """Draw statistics overlay on frame"""
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (350, 180), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # Draw statistics text
        y_offset = 35
        cv2.putText(frame, "Live Detection (YOLOv8 + MediaPipe):", (20, y_offset), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        y_offset += 30
        
        for behavior, count in self.stats.items():
            if count > 0:
                text = f"{behavior.replace('_', ' ').title()}: {count}"
                color = (0, 255, 0) if behavior == 'attentive' else (0, 165, 255)
                if behavior in ['mobile_phone', 'sleeping']:
                    color = (0, 0, 255)
                cv2.putText(frame, text, (20, y_offset), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
                y_offset += 22
    
    def get_frame(self):
        """Get current processed frame"""
        with self.lock:
            return self.frame.copy() if self.frame is not None else None
    
    def get_stats(self):
        """Get current detection statistics"""
        return {
            'stats': self.stats.copy(),
            'alerts': list(self.alerts)
        }
