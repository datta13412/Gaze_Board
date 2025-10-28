"""
MediaPipe-based gaze tracking module with proper eye tracking.
"""
import cv2
import numpy as np
import mediapipe as mp
from typing import Dict, Optional, Tuple
import time

class MediaPipeGazeTracking:
    """Gaze tracking using MediaPipe face mesh with proper eye tracking."""
    
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Proper eye landmarks for MediaPipe face mesh (468 landmarks)
        # Left eye landmarks
        self.LEFT_EYE_INDICES = [
            33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246
        ]
        # Right eye landmarks  
        self.RIGHT_EYE_INDICES = [
            362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398
        ]
        # Iris landmarks (4 points per eye)
        self.LEFT_IRIS_INDICES = [468, 469, 470, 471, 472]
        self.RIGHT_IRIS_INDICES = [473, 474, 475, 476, 477]
        
        # Eye aspect ratio threshold for blink detection
        self.EAR_THRESHOLD = 0.2  # Lower threshold for better blink detection
        self.blink_counter = 0
        self.blink_threshold = 2  # Fewer frames needed for blink detection
        
        # Gaze tracking state
        self.last_gaze_x = 0.5
        self.last_gaze_y = 0.5
        self.face_detected = False
        
        # Calibration data for gaze mapping
        self.calibrated = False
        self.gaze_center_x = 0.5
        self.gaze_center_y = 0.5
        
    def refresh(self, frame):
        """Process frame and update gaze tracking."""
        self.frame = frame
        self.results = self.face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        
    def is_blinking(self):
        """Detect if eyes are blinking using Eye Aspect Ratio."""
        if not self.results or not self.results.multi_face_landmarks:
            self.face_detected = False
            return False
            
        self.face_detected = True
        face_landmarks = self.results.multi_face_landmarks[0]
        
        # Calculate eye aspect ratio for both eyes
        left_ear = self._calculate_ear(face_landmarks, self.LEFT_EYE_INDICES)
        right_ear = self._calculate_ear(face_landmarks, self.RIGHT_EYE_INDICES)
        
        # Average EAR
        ear = (left_ear + right_ear) / 2.0
        
        # Blink detection logic
        if ear < self.EAR_THRESHOLD:
            self.blink_counter += 1
        else:
            self.blink_counter = 0
            
        # Consider it a blink if EAR is low for consecutive frames
        return self.blink_counter >= self.blink_threshold
        
    def _calculate_ear(self, landmarks, eye_indices):
        """Calculate Eye Aspect Ratio (EAR) for blink detection."""
        if len(eye_indices) < 6:
            return 1.0  # Default to open eyes
            
        # Get specific eye landmark points for EAR calculation
        # These are the key points for measuring eye openness
        try:
            # Get the key eye landmarks (simplified to 6 key points)
            key_indices = [eye_indices[0], eye_indices[1], eye_indices[2], 
                          eye_indices[8], eye_indices[9], eye_indices[10]]
            
            eye_points = []
            for idx in key_indices:
                if idx < len(landmarks.landmark):
                    x = landmarks.landmark[idx].x
                    y = landmarks.landmark[idx].y
                    eye_points.append([x, y])
            
            if len(eye_points) < 6:
                return 1.0  # Default to open eyes
                
            eye_points = np.array(eye_points)
            
            # Calculate EAR using the 6 key points
            # Vertical distances (top to bottom of eye)
            v1 = np.linalg.norm(eye_points[1] - eye_points[4])  # Top to bottom
            v2 = np.linalg.norm(eye_points[2] - eye_points[5])  # Top to bottom
            
            # Horizontal distance (left to right of eye)
            h = np.linalg.norm(eye_points[0] - eye_points[3])  # Left to right
            
            # Avoid division by zero
            if h == 0:
                return 1.0
                
            ear = (v1 + v2) / (2.0 * h)
            return ear
            
        except (IndexError, ValueError):
            return 1.0  # Default to open eyes if calculation fails
        
    def horizontal_ratio(self):
        """Get horizontal gaze ratio (0-1) - where you're looking on screen."""
        if not self.face_detected or not self.results or not self.results.multi_face_landmarks:
            return self.last_gaze_x
            
        face_landmarks = self.results.multi_face_landmarks[0]
        
        # Get iris positions relative to eye centers
        left_gaze_x = self._get_iris_relative_position(face_landmarks, self.LEFT_EYE_INDICES, self.LEFT_IRIS_INDICES, 'x')
        right_gaze_x = self._get_iris_relative_position(face_landmarks, self.RIGHT_EYE_INDICES, self.RIGHT_IRIS_INDICES, 'x')
        
        if left_gaze_x is None or right_gaze_x is None:
            return self.last_gaze_x
        
        # Average both eyes for more stable tracking
        gaze_x = (left_gaze_x + right_gaze_x) / 2.0
        
        # Map to screen coordinates (0-1)
        # Positive values = looking right, negative = looking left
        screen_x = 0.5 + gaze_x * 2.0  # Scale to screen width
        
        # Smooth the gaze tracking
        self.last_gaze_x = 0.8 * self.last_gaze_x + 0.2 * screen_x
        
        return min(max(self.last_gaze_x, 0.0), 1.0)
        
    def vertical_ratio(self):
        """Get vertical gaze ratio (0-1) - where you're looking on screen."""
        if not self.face_detected or not self.results or not self.results.multi_face_landmarks:
            return self.last_gaze_y
            
        face_landmarks = self.results.multi_face_landmarks[0]
        
        # Get iris positions relative to eye centers
        left_gaze_y = self._get_iris_relative_position(face_landmarks, self.LEFT_EYE_INDICES, self.LEFT_IRIS_INDICES, 'y')
        right_gaze_y = self._get_iris_relative_position(face_landmarks, self.RIGHT_EYE_INDICES, self.RIGHT_IRIS_INDICES, 'y')
        
        if left_gaze_y is None or right_gaze_y is None:
            return self.last_gaze_y
        
        # Average both eyes
        gaze_y = (left_gaze_y + right_gaze_y) / 2.0
        
        # Map to screen coordinates (0-1)
        # Positive values = looking down, negative = looking up
        screen_y = 0.5 + gaze_y * 2.0  # Scale to screen height
        
        # Smooth the gaze tracking
        self.last_gaze_y = 0.8 * self.last_gaze_y + 0.2 * screen_y
        
        return min(max(self.last_gaze_y, 0.0), 1.0)
        
    def _get_iris_center(self, landmarks, iris_indices):
        """Get center point of iris."""
        iris_points = []
        for idx in iris_indices:
            if idx < len(landmarks.landmark):
                x = landmarks.landmark[idx].x
                y = landmarks.landmark[idx].y
                iris_points.append([x, y])
        
        if len(iris_points) == 0:
            return None
            
        iris_points = np.array(iris_points)
        center = np.mean(iris_points, axis=0)
        return center
    
    def _get_eye_center(self, landmarks, eye_indices):
        """Get center point of eye."""
        eye_points = []
        for idx in eye_indices:
            if idx < len(landmarks.landmark):
                x = landmarks.landmark[idx].x
                y = landmarks.landmark[idx].y
                eye_points.append([x, y])
        
        if len(eye_points) == 0:
            return None
            
        eye_points = np.array(eye_points)
        center = np.mean(eye_points, axis=0)
        return center
    
    def _get_iris_relative_position(self, landmarks, eye_indices, iris_indices, axis):
        """Get iris position relative to eye center."""
        eye_center = self._get_eye_center(landmarks, eye_indices)
        iris_center = self._get_iris_center(landmarks, iris_indices)
        
        if eye_center is None or iris_center is None:
            return None
        
        if axis == 'x':
            # Return horizontal offset (positive = looking right, negative = looking left)
            return iris_center[0] - eye_center[0]
        else:  # axis == 'y'
            # Return vertical offset (positive = looking down, negative = looking up)
            return iris_center[1] - eye_center[1]
    
    def _get_eye_corners(self, landmarks, eye_indices):
        """Get eye corner points (inner and outer corners)."""
        if len(eye_indices) < 6:
            return None
            
        # Get specific corner points from eye indices
        # These are approximate - you might need to adjust based on MediaPipe documentation
        inner_corner = [landmarks.landmark[eye_indices[0]].x, landmarks.landmark[eye_indices[0]].y]
        outer_corner = [landmarks.landmark[eye_indices[8]].x, landmarks.landmark[eye_indices[8]].y]
        
        return {
            'inner': np.array(inner_corner),
            'outer': np.array(outer_corner)
        }
    
    def _calculate_gaze_ratio(self, iris_center, eye_corners):
        """Calculate horizontal gaze ratio based on iris position."""
        if iris_center is None or eye_corners is None:
            return 0.5
            
        # Calculate the position of iris relative to eye corners
        eye_width = np.linalg.norm(eye_corners['outer'] - eye_corners['inner'])
        
        if eye_width == 0:
            return 0.5
            
        # Distance from inner corner to iris center
        iris_distance = np.linalg.norm(iris_center - eye_corners['inner'])
        
        # Normalize to 0-1 range
        ratio = iris_distance / eye_width
        
        return min(max(ratio, 0.0), 1.0)
    
    def _calculate_vertical_gaze_ratio(self, iris_center, eye_corners):
        """Calculate vertical gaze ratio based on iris position."""
        if iris_center is None or eye_corners is None:
            return 0.5
            
        # For vertical tracking, we use the iris Y position relative to eye center
        eye_center_y = (eye_corners['inner'][1] + eye_corners['outer'][1]) / 2.0
        
        # Normalize based on typical eye height (rough approximation)
        eye_height = 0.1  # Approximate eye height as fraction of face
        ratio = (iris_center[1] - eye_center_y) / eye_height + 0.5
        
        return min(max(ratio, 0.0), 1.0)
        
    def is_left(self):
        """Check if looking left."""
        return self.horizontal_ratio() < 0.4
        
    def is_right(self):
        """Check if looking right."""
        return self.horizontal_ratio() > 0.6
        
    def is_center(self):
        """Check if looking center."""
        ratio = self.horizontal_ratio()
        return 0.4 <= ratio <= 0.6
        
    def pupil_left_coords(self):
        """Get left pupil coordinates."""
        if not self.face_detected or not self.results or not self.results.multi_face_landmarks:
            return None
            
        face_landmarks = self.results.multi_face_landmarks[0]
        
        # Get left iris center
        iris_center = self._get_iris_center(face_landmarks, self.LEFT_IRIS_INDICES)
        if iris_center is not None:
            # Convert normalized coordinates to pixel coordinates
            frame_height, frame_width = self.frame.shape[:2]
            x = int(iris_center[0] * frame_width)
            y = int(iris_center[1] * frame_height)
            return (x, y)
        return None
        
    def pupil_right_coords(self):
        """Get right pupil coordinates."""
        if not self.face_detected or not self.results or not self.results.multi_face_landmarks:
            return None
            
        face_landmarks = self.results.multi_face_landmarks[0]
        
        # Get right iris center
        iris_center = self._get_iris_center(face_landmarks, self.RIGHT_IRIS_INDICES)
        if iris_center is not None:
            # Convert normalized coordinates to pixel coordinates
            frame_height, frame_width = self.frame.shape[:2]
            x = int(iris_center[0] * frame_width)
            y = int(iris_center[1] * frame_height)
            return (x, y)
        return None
