#!/usr/bin/env python3
"""
Quick eye tracking test to verify the fixes work.
"""
import cv2
import numpy as np
from backend.app.gaze_mediapipe import MediaPipeGazeTracking

def quick_test():
    """Quick test of the improved gaze tracking."""
    print("🎯 Quick Eye Tracking Test")
    print("=" * 40)
    
    # Initialize gaze tracking
    gaze = MediaPipeGazeTracking()
    print("✅ MediaPipe initialized")
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Could not open webcam")
        return
    
    print("✅ Webcam opened")
    print("\n📋 Test instructions:")
    print("1. Look LEFT - should show 'LEFT'")
    print("2. Look RIGHT - should show 'RIGHT'") 
    print("3. BLINK - should show 'BLINKING'")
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
        
        # Draw status on frame
        height, width = frame.shape[:2]
        
        # Show gaze direction
        if is_left:
            cv2.putText(frame, "LOOKING LEFT", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        elif is_right:
            cv2.putText(frame, "LOOKING RIGHT", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        elif is_center:
            cv2.putText(frame, "LOOKING CENTER", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        # Show blink status
        if is_blinking:
            cv2.putText(frame, "BLINKING!", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
        
        # Show pupil coordinates
        if left_pupil:
            cv2.circle(frame, left_pupil, 8, (255, 0, 0), -1)
            cv2.putText(frame, f"L: {left_pupil}", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        
        if right_pupil:
            cv2.circle(frame, right_pupil, 8, (0, 255, 255), -1)
            cv2.putText(frame, f"R: {right_pupil}", (50, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        # Show gaze ratios
        cv2.putText(frame, f"Gaze: H={h_ratio:.2f}, V={v_ratio:.2f}", 
                   (50, height - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Print status every 30 frames
        frame_count += 1
        if frame_count % 30 == 0:
            print(f"👁️  Gaze: H={h_ratio:.2f}, V={v_ratio:.2f}, Blink={is_blinking}")
            if left_pupil:
                print(f"   Left pupil: {left_pupil}")
            if right_pupil:
                print(f"   Right pupil: {right_pupil}")
        
        cv2.imshow('Eye Tracking Test', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Test completed")

if __name__ == "__main__":
    quick_test()
