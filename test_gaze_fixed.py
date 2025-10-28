#!/usr/bin/env python3
"""
Test the fixed gaze tracking implementation.
"""
import cv2
import numpy as np
from backend.app.gaze_mediapipe import MediaPipeGazeTracking

def test_fixed_gaze_tracking():
    """Test the improved gaze tracking."""
    print("🎯 Testing Fixed Gaze Tracking")
    print("=" * 50)
    
    # Initialize gaze tracking
    gaze = MediaPipeGazeTracking()
    print("✅ MediaPipe initialized")
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Could not open webcam")
        return
    
    print("✅ Webcam opened")
    print("\n📋 Test Instructions:")
    print("1. Look at different corners of the screen")
    print("2. Blink your eyes - should detect blinks")
    print("3. Watch the gaze coordinates change as you look around")
    print("4. Press 'q' to quit")
    print("\n🎬 Starting test...")
    
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Process frame
        gaze.refresh(frame)
        
        # Get gaze data
        h_ratio = gaze.horizontal_ratio()
        v_ratio = gaze.vertical_ratio()
        is_blinking = gaze.is_blinking()
        is_left = gaze.is_left()
        is_right = gaze.is_right()
        is_center = gaze.is_center()
        left_pupil = gaze.pupil_left_coords()
        right_pupil = gaze.pupil_right_coords()
        
        # Draw on frame
        height, width = frame.shape[:2]
        
        # Draw gaze point on screen
        gaze_x = int(h_ratio * width)
        gaze_y = int(v_ratio * height)
        cv2.circle(frame, (gaze_x, gaze_y), 15, (0, 255, 0), 3)
        
        # Draw screen corners for reference
        cv2.circle(frame, (50, 50), 10, (255, 0, 0), 2)  # Top-left
        cv2.circle(frame, (width-50, 50), 10, (255, 0, 0), 2)  # Top-right
        cv2.circle(frame, (50, height-50), 10, (255, 0, 0), 2)  # Bottom-left
        cv2.circle(frame, (width-50, height-50), 10, (255, 0, 0), 2)  # Bottom-right
        
        # Show gaze direction
        if is_left:
            cv2.putText(frame, "LOOKING LEFT", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        elif is_right:
            cv2.putText(frame, "LOOKING RIGHT", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        elif is_center:
            cv2.putText(frame, "LOOKING CENTER", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        # Show blink status
        if is_blinking:
            cv2.putText(frame, "BLINKING!", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
        
        # Show pupil coordinates
        if left_pupil:
            cv2.circle(frame, left_pupil, 8, (255, 0, 0), -1)
            cv2.putText(frame, f"L: {left_pupil}", (50, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        
        if right_pupil:
            cv2.circle(frame, right_pupil, 8, (0, 255, 255), -1)
            cv2.putText(frame, f"R: {right_pupil}", (50, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        # Show gaze coordinates
        cv2.putText(frame, f"Gaze: ({h_ratio:.2f}, {v_ratio:.2f})", 
                   (50, height - 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Show screen position
        cv2.putText(frame, f"Screen: ({gaze_x}, {gaze_y})", 
                   (50, height - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Print status every 30 frames
        frame_count += 1
        if frame_count % 30 == 0:
            print(f"👁️  Gaze: ({h_ratio:.2f}, {v_ratio:.2f}) -> Screen: ({gaze_x}, {gaze_y})")
            print(f"   Blink: {is_blinking}, Left: {is_left}, Right: {is_right}, Center: {is_center}")
            if left_pupil and right_pupil:
                print(f"   Pupils: L{left_pupil}, R{right_pupil}")
        
        cv2.imshow('Fixed Gaze Tracking Test', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Test completed")

if __name__ == "__main__":
    test_fixed_gaze_tracking()



