import cv2
import numpy as np
from ultralytics import YOLO
import math

# Try to import MediaPipe optional
try:
    import mediapipe.python.solutions.pose as mp_pose
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    mp_pose = None

class VideoDetector:
    """
    Handles video processing with YOLOv8 and MediaPipe.
    Includes logic for tracking unknown students across frames.
    """
    
    def __init__(self):
        # Initialize YOLOv8 model
        print("Loading YOLOv8 model for video processing...")
        self.yolo_model = YOLO('yolov8n.pt')
        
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
            except Exception as e:
                print(f"Failed to initialize MediaPipe: {e}")
        
        # Tracking state for unknown students
        # Dictionary mapping ID (str) -> {'bbox': [x1, y1, x2, y2], 'last_seen': frame_num}
        self.unknown_students = {}
        self.next_unknown_id = 1
    
    def process_frame(self, frame, frame_number):
        """
        Process a single frame and return detections.
        
        Args:
            frame: Numpy array (image)
            frame_number: Current frame index
            
        Returns:
            List of detection dicts with keys:
            - unknown_id (str)
            - behavior (str)
            - confidence (float)
            - bbox (normalized dict: x, y, width, height)
        """
        frame_height, frame_width = frame.shape[:2]
        
        # Run YOLO detection
        results = self.yolo_model(frame, verbose=False, conf=0.5)
        
        persons = []
        phones = []
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                
                # Person
                if cls == 0:
                    persons.append({
                        'bbox': (int(x1), int(y1), int(x2), int(y2)),
                        'conf': conf
                    })
                # Cell phone
                elif cls == 67:
                    phones.append({
                        'bbox': (int(x1), int(y1), int(x2), int(y2)),
                        'conf': conf
                    })
        
        detections_data = []
        
        for person in persons:
            x1, y1, x2, y2 = person['bbox']
            
            # 1. Track Unknown Student
            unknown_id = self._get_or_create_id(person['bbox'], frame_number)
            
            # 2. Extract ROI and run MediaPipe
            person_roi = frame[y1:y2, x1:x2]
            pose_results = None
            if self.pose and person_roi.size > 0:
                try:
                    rgb_roi = cv2.cvtColor(person_roi, cv2.COLOR_BGR2RGB)
                    pose_results = self.pose.process(rgb_roi)
                except:
                    pass
            
            # 3. Classify Behavior
            behavior = self._classify_behavior(person, phones, pose_results)
            
            # 4. Prepare result
            # Normalize bbox for database
            norm_bbox = {
                'x': x1 / frame_width,
                'y': y1 / frame_height,
                'width': (x2 - x1) / frame_width,
                'height': (y2 - y1) / frame_height
            }
            
            detections_data.append({
                'unknown_id': unknown_id,
                'behavior': behavior,
                'confidence': person['conf'],
                'bbox': norm_bbox
            })
            
        return detections_data

    def _get_or_create_id(self, bbox, frame_number):
        """
        Assigns an ID to a person bbox based on overlap with previous frames.
        Simple tracking logic.
        """
        x1, y1, x2, y2 = bbox
        center_x = (x1 + x2) / 2
        center_y = (y1 + y2) / 2
        
        # Try to match with existing
        best_match_id = None
        best_overlap = 0.0
        
        ids_to_remove = []
        
        for uid, data in self.unknown_students.items():
            # Check if stale (not seen for 30 frames ~ 1 second)
            if frame_number - data['last_seen'] > 30:
                ids_to_remove.append(uid)
                continue
                
            # Calculate IoU or distance
            last_bbox = data['bbox']
            overlap = self._calculate_iou(bbox, last_bbox)
            
            if overlap > 0.5 and overlap > best_overlap:
                best_overlap = overlap
                best_match_id = uid
        
        # Clean up stale IDs
        for uid in ids_to_remove:
            del self.unknown_students[uid]
            
        if best_match_id:
            # Update existing
            self.unknown_students[best_match_id]['bbox'] = bbox
            self.unknown_students[best_match_id]['last_seen'] = frame_number
            return best_match_id
        else:
            # Create new
            new_id = f"Unknown-{self.next_unknown_id:03d}"
            self.unknown_students[new_id] = {
                'bbox': bbox,
                'last_seen': frame_number
            }
            self.next_unknown_id += 1
            return new_id

    def _calculate_iou(self, boxA, boxB):
        # determine the (x, y)-coordinates of the intersection rectangle
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])

        # compute the area of intersection rectangle
        interArea = max(0, xB - xA + 1) * max(0, yB - yA + 1)

        # compute the area of both the prediction and ground-truth rectangles
        boxAArea = (boxA[2] - boxA[0] + 1) * (boxA[3] - boxA[1] + 1)
        boxBArea = (boxB[2] - boxB[0] + 1) * (boxB[3] - boxB[1] + 1)

        # compute the intersection over union
        iou = interArea / float(boxAArea + boxBArea - interArea)
        return iou

    def _classify_behavior(self, person, phones, pose_results):
        """Classify behavior based on YOLO box and Pose landmarks"""
        
        x1, y1, x2, y2 = person['bbox']

        # 1. Check for mobile phone overlap
        for phone in phones:
            px1, py1, px2, py2 = phone['bbox']
            if self._boxes_overlap((x1, y1, x2, y2), (px1, py1, px2, py2)):
                return 'mobile_phone'
        
        # 2. Analyze Pose
        if pose_results and pose_results.pose_landmarks:
            landmarks = pose_results.pose_landmarks.landmark
            
            nose = landmarks[0]
            left_shoulder = landmarks[11]
            right_shoulder = landmarks[12]
            left_ear = landmarks[7]
            right_ear = landmarks[8]
            
            # Sleeping detection (Head tilt)
            if nose.visibility > 0.5:
                shoulder_y = (left_shoulder.y + right_shoulder.y) / 2
                # Note: These are relative coords within the ROI, but logic still holds loosely
                head_tilt = nose.y - shoulder_y
                if head_tilt > 0.15:
                    return 'sleeping'
            
            # Attentive detection (Facing forward)
            if nose.visibility > 0.5 and left_ear.visibility > 0.5 and right_ear.visibility > 0.5:
                ear_diff = abs(left_ear.x - right_ear.x)
                if ear_diff < 0.2:
                    return 'attentive'
        
        # Default behavior fallbacks
        # If we can't determine, assume distracted or just basic presence
        # But 'attentive' is a reasonable default success state if looking generally forward
        return 'attentive' # Defaulting to attentive to avoid false negative "Distracted" spam
        
        if x2_1 < x1_2 or x2_2 < x1_1: return False
        if y2_1 < y1_2 or y2_2 < y1_1: return False
        return True

    def draw_detections(self, frame, detections):
        """Draw detections on frame"""
        for det in detections:
            bbox = det['bbox']
            behavior = det['behavior']
            confidence = det['confidence']
            unknown_id = det['unknown_id']
            
            # Convert normalized bbox to pixels
            h, w = frame.shape[:2]
            x1 = int(bbox['x'] * w)
            y1 = int(bbox['y'] * h)
            x2 = int((bbox['x'] + bbox['width']) * w)
            y2 = int((bbox['y'] + bbox['height']) * h)
            
            # Color map
            colors = {
                'attentive': (0, 255, 0),      # Green
                'mobile_phone': (0, 0, 255),   # Red
                'sleeping': (255, 0, 0),       # Blue
                'walking': (255, 255, 0),      # Cyan
                'talking': (255, 0, 255),      # Magenta
                'distracted': (0, 165, 255)    # Orange
            }
            color = colors.get(behavior, (255, 255, 255))
            
            # Draw box
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            
            # Draw label
            label = f"{unknown_id} | {behavior.title()} ({confidence:.2f})"
            (w_label, h_label), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
            cv2.rectangle(frame, (x1, y1 - 20), (x1 + w_label, y1), color, -1)
            cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
        return frame
