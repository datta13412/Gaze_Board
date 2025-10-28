#!/usr/bin/env python3
"""
Simple gaze tracking test with better blink detection.
"""
import cv2
import numpy as np
import mediapipe as mp

def test_simple_gaze():
    """Simple test with MediaPipe directly."""
    print("🎯 Simple Gaze Tracking Test")
    print("=" * 40)
    
    # Initialize MediaPipe
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Could not open webcam")
        return
    
    print("✅ Webcam opened")
    print("\n📋 Test: Look around and blink!")
    print("Press 'q' to quit")
    
    frame_count = 0
    blink_counter = 0
    ear_threshold = 0.25
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Process frame
        results = face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        
        # Draw face mesh
        if results.multi_face_landmarks:
            face_landmarks = results.multi_face_landmarks[0]
            
            # Calculate EAR for blink detection
            left_ear = calculate_ear(face_landmarks, 'left')
            right_ear = calculate_ear(face_landmarks, 'right')
            avg_ear = (left_ear + right_ear) / 2.0
            
            # Blink detection
            if avg_ear < ear_threshold:
                blink_counter += 1
                cv2.putText(frame, "BLINKING!", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            else:
                blink_counter = 0
            
            # Get iris positions
            left_iris = get_iris_position(face_landmarks, 'left')
            right_iris = get_iris_position(face_landmarks, 'right')
            
            # Draw iris positions
            if left_iris:
                cv2.circle(frame, left_iris, 8, (255, 0, 0), -1)
            if right_iris:
                cv2.circle(frame, right_iris, 8, (0, 255, 255), -1)
            
            # Show EAR values
            cv2.putText(frame, f"EAR: {avg_ear:.3f}", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Print status every 30 frames
            frame_count += 1
            if frame_count % 30 == 0:
                print(f"EAR: {avg_ear:.3f}, Blink: {blink_counter > 2}")
                if left_iris and right_iris:
                    print(f"  Iris: L{left_iris}, R{right_iris}")
        
        cv2.imshow('Simple Gaze Test', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Test completed")

def calculate_ear(landmarks, eye):
    """Calculate Eye Aspect Ratio."""
    if eye == 'left':
        # Left eye key points
        points = [33, 160, 158, 133, 153, 144]
    else:
        # Right eye key points  
        points = [362, 385, 387, 263, 373, 380]
    
    try:
        # Get eye landmark coordinates
        eye_coords = []
        for idx in points:
            if idx < len(landmarks.landmark):
                x = landmarks.landmark[idx].x
                y = landmarks.landmark[idx].y
                eye_coords.append([x, y])
        
        if len(eye_coords) < 6:
            return 1.0
        
        eye_coords = np.array(eye_coords)
        
        # Calculate EAR
        # Vertical distances
        v1 = np.linalg.norm(eye_coords[1] - eye_coords[5])
        v2 = np.linalg.norm(eye_coords[2] - eye_coords[4])
        
        # Horizontal distance
        h = np.linalg.norm(eye_coords[0] - eye_coords[3])
        
        if h == 0:
            return 1.0
            
        ear = (v1 + v2) / (2.0 * h)
        return ear
        
    except (IndexError, ValueError):
        return 1.0

def get_iris_position(landmarks, eye):
    """Get iris center position."""
    if eye == 'left':
        iris_indices = [468, 469, 470, 471, 472]
    else:
        iris_indices = [473, 474, 475, 476, 477]
    
    try:
        iris_points = []
        for idx in iris_indices:
            if idx < len(landmarks.landmark):
                x = landmarks.landmark[idx].x
                y = landmarks.landmark[idx].y
                iris_points.append([x, y])
        
        if len(iris_points) == 0:
            return None
        
        # Convert to pixel coordinates
        iris_points = np.array(iris_points)
        center = np.mean(iris_points, axis=0)
        
        # Convert normalized coordinates to pixel coordinates
        # Assuming 640x480 frame
        x = int(center[0] * 640)
        y = int(center[1] * 480)
        
        return (x, y)
        
    except (IndexError, ValueError):
        return None

if __name__ == "__main__":
    test_simple_gaze()
