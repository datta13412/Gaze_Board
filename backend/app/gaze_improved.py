#!/usr/bin/env python3
"""
Improved gaze tracker with better blink detection and pupil tracking.
"""
import cv2
import numpy as np
import mediapipe as mp

class ImprovedGazeTracker:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        # Eye landmark indices for better pupil detection
        self.LEFT_EYE_INDICES = [
            33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246
        ]
        self.RIGHT_EYE_INDICES = [
            362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398
        ]
        
        # Iris landmarks - try different approach
        self.LEFT_IRIS_INDICES = [468, 469, 470, 471, 472]
        self.RIGHT_IRIS_INDICES = [473, 474, 475, 476, 477]
        
        # Improved blink detection
        self.EAR_THRESHOLD = 0.20  # Lower threshold for better detection
        self.blink_counter = 0
        self.blink_threshold = 3  # More frames for reliable detection
        self.is_blinking = False
        self.ear_history = []
        self.ear_history_size = 5
        
        # Calibration data
        self.calibration_points = []
        self.calibrated = False
        
        # Calibration positions (Center, Up, Down, Left, Right)
        self.calibration_positions = [
            (0.5, 0.5),  # Center
            (0.5, 0.25), # Up
            (0.5, 0.75), # Down
            (0.3, 0.5),  # Left
            (0.7, 0.5),  # Right
        ]
        
        self.calibration_names = [
            "Center",
            "Up",
            "Down",
            "Left",
            "Right",
        ]
        
        # Gaze mapping
        self.gaze_mapping = None
        
        # Smoothing
        self.gaze_history = []
        self.history_size = 6
        
    def calibrate(self, cap):
        """Perform calibration with better pupil detection."""
        print("🎯 Improved Gaze Tracker Calibration")
        print("=" * 50)
        print("Better pupil detection and blink detection!")
        print()
        
        self.calibration_points = []
        
        for i, (screen_x, screen_y) in enumerate(self.calibration_positions):
            print(f"📍 Calibration Point {i+1}/5: {self.calibration_names[i]}")
            print(f"   Look at the {self.calibration_names[i].lower()} of your screen")
            print("   Press SPACE when ready, ESC to cancel")
            print()
            
            if not self._calibrate_single_point(cap, screen_x, screen_y, self.calibration_names[i]):
                print("❌ Calibration cancelled")
                return False
            
            # Store calibration data
            if self.calibration_points:
                last_point = self.calibration_points[-1]
                print(f"✅ {self.calibration_names[i]} calibrated")
                print(f"   Screen: ({screen_x:.1f}, {screen_y:.1f})")
                print(f"   Left Iris: ({last_point['left_iris'][0]:.3f}, {last_point['left_iris'][1]:.3f})")
                print(f"   Right Iris: ({last_point['right_iris'][0]:.3f}, {last_point['right_iris'][1]:.3f})")
                print(f"   EAR: {last_point['ear']:.3f}")
                print()
        
        # Calculate gaze mapping
        self._calculate_gaze_mapping()
        self.calibrated = True
        
        print("🎉 Calibration completed!")
        print("✅ Ready for improved gaze tracking!")
        return True
    
    def _calibrate_single_point(self, cap, target_screen_x, target_screen_y, point_name):
        """Calibrate a single screen position with better pupil detection."""
        while True:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Flip frame horizontally
            frame = cv2.flip(frame, 1)
            
            # Draw target position on screen
            h, w = frame.shape[:2]
            target_pixel_x = int(target_screen_x * w)
            target_pixel_y = int(target_screen_y * h)
            
            # Draw target crosshair
            cv2.line(frame, (target_pixel_x - 30, target_pixel_y), 
                    (target_pixel_x + 30, target_pixel_y), (0, 255, 0), 3)
            cv2.line(frame, (target_pixel_x, target_pixel_y - 30), 
                    (target_pixel_x, target_pixel_y + 30), (0, 255, 0), 3)
            cv2.circle(frame, (target_pixel_x, target_pixel_y), 20, (0, 255, 0), 3)
            
            # Process frame
            results = self.face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            
            if results.multi_face_landmarks:
                face_landmarks = results.multi_face_landmarks[0]
                
                # Get iris positions with better detection
                left_iris = self._get_iris_center_improved(face_landmarks, self.LEFT_IRIS_INDICES)
                right_iris = self._get_iris_center_improved(face_landmarks, self.RIGHT_IRIS_INDICES)
                
                # Calculate EAR for blink detection
                ear = self._calculate_ear_improved(face_landmarks)
                
                if left_iris is not None and right_iris is not None:
                    # Draw iris positions
                    cv2.circle(frame, self._norm_to_pixel(left_iris), 8, (255, 0, 0), -1)
                    cv2.circle(frame, self._norm_to_pixel(right_iris), 8, (0, 255, 255), -1)
                    
                    # Show iris coordinates and EAR
                    cv2.putText(frame, f"L: {left_iris[0]:.3f}, {left_iris[1]:.3f}", 
                               (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
                    cv2.putText(frame, f"R: {right_iris[0]:.3f}, {right_iris[1]:.3f}", 
                               (50, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                    cv2.putText(frame, f"EAR: {ear:.3f}", 
                               (50, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            
            cv2.putText(frame, f"Look at {point_name}", (50, 140), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.putText(frame, "Press SPACE when ready", (50, 180), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            
            cv2.imshow('Improved Gaze Tracker Calibration', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):  # Space key
                if results.multi_face_landmarks:
                    face_landmarks = results.multi_face_landmarks[0]
                    left_iris = self._get_iris_center_improved(face_landmarks, self.LEFT_IRIS_INDICES)
                    right_iris = self._get_iris_center_improved(face_landmarks, self.RIGHT_IRIS_INDICES)
                    ear = self._calculate_ear_improved(face_landmarks)
                    
                    if left_iris is not None and right_iris is not None:
                        # Store calibration point with EAR
                        self.calibration_points.append({
                            'screen_x': target_screen_x,
                            'screen_y': target_screen_y,
                            'left_iris': left_iris,
                            'right_iris': right_iris,
                            'ear': ear
                        })
                        return True
            elif key == 27:  # ESC key
                return False
        
        return False
    
    def _calculate_ear_improved(self, landmarks):
        """Improved EAR calculation for better blink detection."""
        try:
            # Left eye EAR
            left_ear = self._calculate_ear(landmarks, self.LEFT_EYE_INDICES)
            # Right eye EAR
            right_ear = self._calculate_ear(landmarks, self.RIGHT_EYE_INDICES)
            
            # Average EAR
            ear = (left_ear + right_ear) / 2.0
            
            # Add to history for smoothing
            self.ear_history.append(ear)
            if len(self.ear_history) > self.ear_history_size:
                self.ear_history.pop(0)
            
            # Return smoothed EAR
            return sum(self.ear_history) / len(self.ear_history)
            
        except:
            return 1.0
    
    def _calculate_ear(self, landmarks, eye_indices):
        """Calculate Eye Aspect Ratio."""
        if len(eye_indices) < 6:
            return 1.0
            
        try:
            # Get the key eye landmarks
            key_indices = [eye_indices[0], eye_indices[1], eye_indices[2], 
                          eye_indices[8], eye_indices[9], eye_indices[10]]
            
            eye_points = []
            for idx in key_indices:
                if idx < len(landmarks.landmark):
                    x = landmarks.landmark[idx].x
                    y = landmarks.landmark[idx].y
                    eye_points.append([x, y])
            
            if len(eye_points) < 6:
                return 1.0
                
            eye_points = np.array(eye_points)
            
            # Calculate EAR using the 6 key points
            v1 = np.linalg.norm(eye_points[1] - eye_points[4])
            v2 = np.linalg.norm(eye_points[2] - eye_points[5])
            h = np.linalg.norm(eye_points[0] - eye_points[3])
            
            if h == 0:
                return 1.0
                
            ear = (v1 + v2) / (2.0 * h)
            return ear
            
        except:
            return 1.0
    
    def _get_iris_center_improved(self, landmarks, iris_indices):
        """Improved iris center detection."""
        try:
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
            
        except:
            return None
    
    def _detect_blink_improved(self, landmarks):
        """Improved blink detection."""
        ear = self._calculate_ear_improved(landmarks)
        
        # Blink detection logic
        if ear < self.EAR_THRESHOLD:
            self.blink_counter += 1
        else:
            self.blink_counter = 0
        
        # Consider it a blink if EAR is low for consecutive frames
        self.is_blinking = self.blink_counter >= self.blink_threshold
        return self.is_blinking, ear
    
    def _calculate_gaze_mapping(self):
        """Calculate gaze mapping with reduced sensitivity."""
        if len(self.calibration_points) < 3:
            print("❌ Need at least 3 calibration points")
            return
        
        print("🧮 Calculating gaze mapping...")
        
        # Prepare data for mapping
        left_iris_x = np.array([p['left_iris'][0] for p in self.calibration_points])
        left_iris_y = np.array([p['left_iris'][1] for p in self.calibration_points])
        right_iris_x = np.array([p['right_iris'][0] for p in self.calibration_points])
        right_iris_y = np.array([p['right_iris'][1] for p in self.calibration_points])
        
        screen_x = np.array([p['screen_x'] for p in self.calibration_points])
        screen_y = np.array([p['screen_y'] for p in self.calibration_points])
        
        print("📊 Calibration Data:")
        for i, point in enumerate(self.calibration_points):
            print(f"  Point {i+1}: Screen({point['screen_x']:.1f}, {point['screen_y']:.1f}) -> "
                  f"L({point['left_iris'][0]:.3f}, {point['left_iris'][1]:.3f}) "
                  f"R({point['right_iris'][0]:.3f}, {point['right_iris'][1]:.3f}) EAR: {point['ear']:.3f}")
        
        # Calculate center iris positions
        center_left_x = left_iris_x[0]  # Center point
        center_left_y = left_iris_y[0]
        center_right_x = right_iris_x[0]
        center_right_y = right_iris_y[0]
        
        # Calculate ranges for iris movement
        left_x_range = np.max(left_iris_x) - np.min(left_iris_x)
        left_y_range = np.max(left_iris_y) - np.min(left_iris_y)
        right_x_range = np.max(right_iris_x) - np.min(right_iris_x)
        right_y_range = np.max(right_iris_y) - np.min(right_iris_y)
        
        # Calculate screen ranges
        screen_x_range = np.max(screen_x) - np.min(screen_x)
        screen_y_range = np.max(screen_y) - np.min(screen_y)
        
        # Reduced sensitivity
        sensitivity_factor = 0.6
        
        print(f"📏 Iris ranges - Left X: {left_x_range:.3f}, Y: {left_y_range:.3f}")
        print(f"📏 Iris ranges - Right X: {right_x_range:.3f}, Y: {right_y_range:.3f}")
        print(f"📏 Screen ranges - X: {screen_x_range:.1f}, Y: {screen_y_range:.1f}")
        print(f"🎯 Sensitivity factor: {sensitivity_factor}")
        
        # Store mapping parameters
        self.gaze_mapping = {
            'center_left_x': center_left_x,
            'center_left_y': center_left_y,
            'center_right_x': center_right_x,
            'center_right_y': center_right_y,
            'left_x_scale': (screen_x_range / left_x_range * sensitivity_factor) if left_x_range > 0 else 1.0,
            'left_y_scale': (screen_y_range / left_y_range * sensitivity_factor) if left_y_range > 0 else 1.0,
            'right_x_scale': (screen_x_range / right_x_range * sensitivity_factor) if right_x_range > 0 else 1.0,
            'right_y_scale': (screen_y_range / right_y_range * sensitivity_factor) if right_y_range > 0 else 1.0,
            'screen_min_x': np.min(screen_x),
            'screen_min_y': np.min(screen_y)
        }
        
        print("✅ Gaze mapping calculated")
    
    def get_gaze_position(self, frame):
        """Get gaze position. If uncalibrated, use eye-relative mapping so eye-only motion moves the dot."""
        # Flip frame horizontally to match front-camera UX
        frame = cv2.flip(frame, 1)

        results = self.face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

        if not results.multi_face_landmarks:
            gaze_x, gaze_y = self._get_smoothed_gaze()
            return gaze_x, gaze_y, False, None, None, False, 1.0

        face_landmarks = results.multi_face_landmarks[0]

        # Detect blink first
        is_blinking, ear = self._detect_blink_improved(face_landmarks)

        # If blinking, return last known position and don't update
        if is_blinking:
            gaze_x, gaze_y = self._get_smoothed_gaze()
            return gaze_x, gaze_y, True, None, None, True, ear

        # Get current iris positions
        left_iris = self._get_iris_center_improved(face_landmarks, self.LEFT_IRIS_INDICES)
        right_iris = self._get_iris_center_improved(face_landmarks, self.RIGHT_IRIS_INDICES)

        if left_iris is None or right_iris is None:
            gaze_x, gaze_y = self._get_smoothed_gaze()
            return gaze_x, gaze_y, False, None, None, False, ear

        if self.calibrated and self.gaze_mapping is not None:
            # Apply calibrated mapping
            mapping = self.gaze_mapping
            left_offset_x = left_iris[0] - mapping['center_left_x']
            left_offset_y = left_iris[1] - mapping['center_left_y']
            right_offset_x = right_iris[0] - mapping['center_right_x']
            right_offset_y = right_iris[1] - mapping['center_right_y']

            avg_offset_x = (left_offset_x + right_offset_x) / 2.0
            avg_offset_y = (left_offset_y + right_offset_y) / 2.0

            gaze_x = mapping['screen_min_x'] + avg_offset_x * mapping['left_x_scale']
            gaze_y = mapping['screen_min_y'] + avg_offset_y * mapping['left_y_scale']
        else:
            # Uncalibrated eye-relative mapping: iris center relative to eye box
            def _eye_center_and_size(idx_list):
                xs = [face_landmarks.landmark[i].x for i in idx_list if i < len(face_landmarks.landmark)]
                ys = [face_landmarks.landmark[i].y for i in idx_list if i < len(face_landmarks.landmark)]
                if not xs or not ys:
                    return 0.5, 0.5, 1e-6, 1e-6
                cx = float(sum(xs) / len(xs))
                cy = float(sum(ys) / len(ys))
                w = float(max(xs) - min(xs))
                h = float(max(ys) - min(ys))
                return cx, cy, max(w, 1e-6), max(h, 1e-6)

            lc_x, lc_y, lw, lh = _eye_center_and_size(self.LEFT_EYE_INDICES)
            rc_x, rc_y, rw, rh = _eye_center_and_size(self.RIGHT_EYE_INDICES)

            rel_lx = (float(left_iris[0]) - lc_x) / lw
            rel_ly = (float(left_iris[1]) - lc_y) / lh
            rel_rx = (float(right_iris[0]) - rc_x) / rw
            rel_ry = (float(right_iris[1]) - rc_y) / rh

            rel_x = (rel_lx + rel_rx) / 2.0
            rel_y = (rel_ly + rel_ry) / 2.0

            gain = 0.7  # map relative displacement into screen coords
            gaze_x = 0.5 + max(-0.5, min(0.5, rel_x * gain))
            gaze_y = 0.5 + max(-0.5, min(0.5, rel_y * gain))

        gaze_x = max(0.0, min(1.0, float(gaze_x)))
        gaze_y = max(0.0, min(1.0, float(gaze_y)))

        # Smooth and return
        self.gaze_history.append((gaze_x, gaze_y))
        if len(self.gaze_history) > self.history_size:
            self.gaze_history.pop(0)
        gaze_x, gaze_y = self._get_smoothed_gaze()
        return gaze_x, gaze_y, True, left_iris, right_iris, False, ear
    
    def _get_smoothed_gaze(self):
        """Get smoothed gaze position from history."""
        if not self.gaze_history:
            return 0.5, 0.5
        
        avg_x = sum(pos[0] for pos in self.gaze_history) / len(self.gaze_history)
        avg_y = sum(pos[1] for pos in self.gaze_history) / len(self.gaze_history)
        
        return avg_x, avg_y
    
    def _norm_to_pixel(self, norm_pos):
        """Convert normalized coordinates to pixel coordinates."""
        return (int(norm_pos[0] * 640), int(norm_pos[1] * 480))

def test_improved_gaze_tracker():
    """Test the improved gaze tracker."""
    print("🎯 Improved Gaze Tracker Test")
    print("=" * 50)
    
    # Initialize tracker
    tracker = ImprovedGazeTracker()
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Could not open webcam")
        return
    
    print("✅ Webcam opened")
    
    # Perform calibration
    if not tracker.calibrate(cap):
        print("❌ Calibration failed")
        return
    
    print("\n🎬 Starting improved gaze tracking...")
    print("Features:")
    print("✅ Better blink detection with EAR smoothing")
    print("✅ Improved pupil detection")
    print("✅ Gaze tracking pauses during blinks")
    print("Press 'q' to quit, 'r' to recalibrate")
    
    frame_count = 0
    last_dir = "CENTER"
    stable_dir = "CENTER"
    stable_count = 0
    # EMA smoothing and neutral bias for direction
    ema_dx, ema_dy = 0.0, 0.0
    bias_dx, bias_dy = 0.0, 0.0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Get gaze position
        gaze_x, gaze_y, tracking, left_iris, right_iris, is_blinking, ear = tracker.get_gaze_position(frame)

        # Classify direction from gaze (eye-only target)
        raw_dx = float(gaze_x) - 0.5
        raw_dy = float(gaze_y) - 0.5
        # EMA smoothing
        a = 0.25
        ema_dx = (1 - a) * ema_dx + a * raw_dx
        ema_dy = (1 - a) * ema_dy + a * raw_dy
        # Apply bias (recenter)
        dx = ema_dx - bias_dx
        dy = ema_dy - bias_dy
        # Hysteresis thresholds
        enterX, enterY = 0.14, 0.14
        exitX, exitY = 0.08, 0.08
        deadX = exitX
        deadY = exitY
        # Decide per-axis with hysteresis
        def axis_dir(val, prev):
            if prev == 0:
                if val > enterX: return 1
                if val < -enterX: return -1
                return 0
            else:
                if prev > 0 and val > exitX: return 1
                if prev < 0 and val < -exitX: return -1
                return 0
        ax = axis_dir(dx, 0)
        ay = axis_dir(dy, 0)
        if abs(dx) <= deadX and abs(dy) <= deadY:
            cur_dir = "CENTER"
        elif abs(dx) >= abs(dy):
            cur_dir = "RIGHT" if dx > 0 else "LEFT"
        else:
            cur_dir = "DOWN" if dy > 0 else "UP"

        # Simple stability filter to reduce flicker
        if cur_dir == last_dir:
            stable_count += 1
        else:
            stable_count = 0
        if stable_count >= 3:
            stable_dir = cur_dir
        last_dir = cur_dir
        
        # Convert to screen coordinates
        screen_x = int(gaze_x * frame.shape[1])
        screen_y = int(gaze_y * frame.shape[0])
        
        # Draw gaze point
        if is_blinking:
            cv2.circle(frame, (screen_x, screen_y), 20, (0, 0, 255), 3)  # Red during blink
            cv2.putText(frame, "BLINKING!", (50, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        else:
            cv2.circle(frame, (screen_x, screen_y), 15, (0, 255, 0), 3)  # Green when tracking
            cv2.circle(frame, (screen_x, screen_y), 5, (0, 255, 0), -1)
        
        # Draw screen corners for reference
        h, w = frame.shape[:2]
        cv2.circle(frame, (50, 50), 15, (255, 0, 0), 3)  # Top-left
        cv2.circle(frame, (w-50, 50), 15, (255, 0, 0), 3)  # Top-right
        cv2.circle(frame, (50, h-50), 15, (255, 0, 0), 3)  # Bottom-left
        cv2.circle(frame, (w-50, h-50), 15, (255, 0, 0), 3)  # Bottom-right
        
        # Show status
        cv2.putText(frame, f"Gaze: ({gaze_x:.3f}, {gaze_y:.3f})", (50, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, f"Screen: ({screen_x}, {screen_y})", (50, 80), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, f"EAR: {ear:.3f}", (50, 110), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        cv2.putText(frame, f"DIR: {stable_dir}", (50, 140),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

        # Draw an arrow from screen center indicating stable direction
        cx, cy = w // 2, h // 2
        arrow_len = int(min(w, h) * 0.15)
        tx, ty = cx, cy
        if stable_dir == "LEFT":
            tx -= arrow_len
        elif stable_dir == "RIGHT":
            tx += arrow_len
        elif stable_dir == "UP":
            ty -= arrow_len
        elif stable_dir == "DOWN":
            ty += arrow_len
        if stable_dir != "CENTER":
            cv2.arrowedLine(frame, (cx, cy), (tx, ty), (0, 255, 255), 3, tipLength=0.2)
        
        # Draw iris positions
        if left_iris is not None:
            cv2.circle(frame, tracker._norm_to_pixel(left_iris), 5, (255, 0, 0), -1)
        if right_iris is not None:
            cv2.circle(frame, tracker._norm_to_pixel(right_iris), 5, (0, 255, 255), -1)
        
        # Print status every 30 frames
        frame_count += 1
        if frame_count % 30 == 0:
            print(f"👁️  Gaze: ({gaze_x:.3f}, {gaze_y:.3f}) -> Screen: ({screen_x}, {screen_y})")
            print(f"   EAR: {ear:.3f}, Blinking: {is_blinking}")
            print(f"   Direction: {stable_dir}")
            if tracking:
                if is_blinking:
                    print(f"   Status: 👁️ BLINKING - gaze tracking paused")
                else:
                    print(f"   Status: ✅ Tracking - Iris: L{left_iris}, R{right_iris}")
            else:
                print(f"   Status: ❌ No tracking")
        
        cv2.imshow('Improved Gaze Tracker', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('r'):
            print("🔄 Recalibrating...")
            tracker.calibrate(cap)
        elif key == ord('c'):
            # Re-center: take current EMA as neutral bias
            bias_dx, bias_dy = ema_dx, ema_dy
            print(f"🔧 Recentered neutrality: bias_dx={bias_dx:.3f}, bias_dy={bias_dy:.3f}")
    
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Test completed")

if __name__ == "__main__":
    test_improved_gaze_tracker()
