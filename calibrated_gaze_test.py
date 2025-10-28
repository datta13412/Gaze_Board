#!/usr/bin/env python3
"""
Calibrated gaze tracking with improved accuracy.
"""
import cv2
import numpy as np
import mediapipe as mp

class CalibratedGazeTracker:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # More accurate eye landmark indices for MediaPipe
        self.LEFT_EYE_INDICES = [
            33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246
        ]
        self.RIGHT_EYE_INDICES = [
            362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398
        ]
        
        # Iris landmarks (corrected indices)
        self.LEFT_IRIS_INDICES = [468, 469, 470, 471, 472]
        self.RIGHT_IRIS_INDICES = [473, 474, 475, 476, 477]
        
        # Calibration data
        self.calibrated = False
        self.center_iris_pos = None
        self.eye_center_pos = None
        self.gaze_sensitivity = 1.0
        
        # Smoothing
        self.gaze_history = []
        self.history_size = 5
        
    def calibrate(self, cap):
        """Calibrate the gaze tracker to the user's neutral position."""
        print("🎯 Calibrating gaze tracker...")
        print("Look straight ahead at the center of the screen")
        print("Press SPACE when ready, ESC to cancel")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                continue
                
            results = self.face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            
            if results.multi_face_landmarks:
                face_landmarks = results.multi_face_landmarks[0]
                
                # Get current iris and eye positions
                left_iris = self._get_iris_center(face_landmarks, self.LEFT_IRIS_INDICES)
                right_iris = self._get_iris_center(face_landmarks, self.RIGHT_IRIS_INDICES)
                left_eye = self._get_eye_center(face_landmarks, self.LEFT_EYE_INDICES)
                right_eye = self._get_eye_center(face_landmarks, self.RIGHT_EYE_INDICES)
                
                if left_iris is not None and right_iris is not None and left_eye is not None and right_eye is not None:
                    # Draw calibration points
                    cv2.circle(frame, self._norm_to_pixel(left_iris), 8, (0, 255, 0), -1)
                    cv2.circle(frame, self._norm_to_pixel(right_iris), 8, (0, 255, 0), -1)
                    cv2.circle(frame, self._norm_to_pixel(left_eye), 5, (255, 0, 0), -1)
                    cv2.circle(frame, self._norm_to_pixel(right_eye), 5, (255, 0, 0), -1)
                    
                    cv2.putText(frame, "Look straight ahead - Press SPACE", (50, 50), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            cv2.imshow('Calibration', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):  # Space key
                if results.multi_face_landmarks:
                    face_landmarks = results.multi_face_landmarks[0]
                    self._perform_calibration(face_landmarks)
                    print("✅ Calibration completed!")
                    return True
            elif key == 27:  # ESC key
                print("❌ Calibration cancelled")
                return False
                
        return False
    
    def _perform_calibration(self, landmarks):
        """Perform the actual calibration."""
        left_iris = self._get_iris_center(landmarks, self.LEFT_IRIS_INDICES)
        right_iris = self._get_iris_center(landmarks, self.RIGHT_IRIS_INDICES)
        left_eye = self._get_eye_center(landmarks, self.LEFT_EYE_INDICES)
        right_eye = self._get_eye_center(landmarks, self.RIGHT_EYE_INDICES)
        
        if left_iris is not None and right_iris is not None and left_eye is not None and right_eye is not None:
            # Store calibration data
            self.center_iris_pos = {
                'left': left_iris,
                'right': right_iris
            }
            self.eye_center_pos = {
                'left': left_eye,
                'right': right_eye
            }
            
            self.calibrated = True
            print(f"Calibrated iris positions: L{left_iris}, R{right_iris}")
            print(f"Calibrated eye centers: L{left_eye}, R{right_eye}")
    
    def get_gaze_position(self, frame):
        """Get calibrated gaze position."""
        if not self.calibrated:
            return 0.5, 0.5, False, None, None
            
        results = self.face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        
        if not results.multi_face_landmarks:
            gaze_x, gaze_y = self._get_smoothed_gaze()
            return gaze_x, gaze_y, False, None, None
            
        face_landmarks = results.multi_face_landmarks[0]
        
        # Get current positions
        left_iris = self._get_iris_center(face_landmarks, self.LEFT_IRIS_INDICES)
        right_iris = self._get_iris_center(face_landmarks, self.RIGHT_IRIS_INDICES)
        
        if left_iris is None or right_iris is None:
            gaze_x, gaze_y = self._get_smoothed_gaze()
            return gaze_x, gaze_y, False, None, None
        
        # Calculate gaze offset from calibrated center
        left_offset = np.array(left_iris) - np.array(self.center_iris_pos['left'])
        right_offset = np.array(right_iris) - np.array(self.center_iris_pos['right'])
        
        # Average both eyes
        avg_offset = (left_offset + right_offset) / 2.0
        
        # Convert to screen coordinates (0-1)
        # Scale the sensitivity
        gaze_x = 0.5 + avg_offset[0] * self.gaze_sensitivity * 3.0  # Increased sensitivity
        gaze_y = 0.5 + avg_offset[1] * self.gaze_sensitivity * 3.0
        
        # Clamp to screen bounds
        gaze_x = max(0.0, min(1.0, gaze_x))
        gaze_y = max(0.0, min(1.0, gaze_y))
        
        # Add to history for smoothing
        self.gaze_history.append((gaze_x, gaze_y))
        if len(self.gaze_history) > self.history_size:
            self.gaze_history.pop(0)
        
        gaze_x, gaze_y = self._get_smoothed_gaze()
        return gaze_x, gaze_y, True, left_iris, right_iris
    
    def _get_smoothed_gaze(self):
        """Get smoothed gaze position from history."""
        if not self.gaze_history:
            return 0.5, 0.5
        
        avg_x = sum(pos[0] for pos in self.gaze_history) / len(self.gaze_history)
        avg_y = sum(pos[1] for pos in self.gaze_history) / len(self.gaze_history)
        
        return avg_x, avg_y
    
    def _get_iris_center(self, landmarks, iris_indices):
        """Get iris center position."""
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
        """Get eye center position."""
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
    
    def _norm_to_pixel(self, norm_pos):
        """Convert normalized coordinates to pixel coordinates."""
        return (int(norm_pos[0] * 640), int(norm_pos[1] * 480))

def test_calibrated_gaze():
    """Test the calibrated gaze tracking."""
    print("🎯 Calibrated Gaze Tracking Test")
    print("=" * 50)
    
    # Initialize tracker
    tracker = CalibratedGazeTracker()
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Could not open webcam")
        return
    
    print("✅ Webcam opened")
    
    # Calibrate first
    if not tracker.calibrate(cap):
        print("❌ Calibration failed")
        return
    
    print("\n🎬 Starting calibrated tracking...")
    print("Look at different parts of the screen")
    print("Press 'q' to quit, 'r' to recalibrate")
    
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Get gaze position
        gaze_x, gaze_y, tracking, left_iris, right_iris = tracker.get_gaze_position(frame)
        
        # Convert to screen coordinates
        screen_x = int(gaze_x * frame.shape[1])
        screen_y = int(gaze_y * frame.shape[0])
        
        # Draw gaze point
        cv2.circle(frame, (screen_x, screen_y), 15, (0, 255, 0), 3)
        
        # Draw screen corners for reference
        h, w = frame.shape[:2]
        cv2.circle(frame, (50, 50), 10, (255, 0, 0), 2)  # Top-left
        cv2.circle(frame, (w-50, 50), 10, (255, 0, 0), 2)  # Top-right
        cv2.circle(frame, (50, h-50), 10, (255, 0, 0), 2)  # Bottom-left
        cv2.circle(frame, (w-50, h-50), 10, (255, 0, 0), 2)  # Bottom-right
        
        # Show status
        cv2.putText(frame, f"Gaze: ({gaze_x:.2f}, {gaze_y:.2f})", (50, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, f"Screen: ({screen_x}, {screen_y})", (50, 80), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Draw iris positions
        if left_iris is not None:
            cv2.circle(frame, tracker._norm_to_pixel(left_iris), 5, (255, 0, 0), -1)
        if right_iris is not None:
            cv2.circle(frame, tracker._norm_to_pixel(right_iris), 5, (0, 255, 255), -1)
        
        # Print status every 30 frames
        frame_count += 1
        if frame_count % 30 == 0:
            print(f"👁️  Gaze: ({gaze_x:.2f}, {gaze_y:.2f}) -> Screen: ({screen_x}, {screen_y})")
            if tracking:
                print(f"   Tracking: ✅ Iris: L{left_iris}, R{right_iris}")
            else:
                print(f"   Tracking: ❌")
        
        cv2.imshow('Calibrated Gaze Tracking', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('r'):
            print("🔄 Recalibrating...")
            tracker.calibrate(cap)
    
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Test completed")

if __name__ == "__main__":
    test_calibrated_gaze()
