#!/usr/bin/env python3
"""
Standalone eye tracking test script.
Tests MediaPipe gaze tracking with webcam input.
"""
import cv2
import numpy as np
import time
from backend.app.gaze_mediapipe import MediaPipeGazeTracking

def test_gaze_tracking():
    """Test gaze tracking with webcam input."""
    print("🎯 Eye Tracking Test")
    print("=" * 50)
    
    # Initialize gaze tracking
    gaze = MediaPipeGazeTracking()
    print("✅ MediaPipe gaze tracking initialized")
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Error: Could not open webcam")
        return
    
    print("✅ Webcam opened successfully")
    print("\n📋 Instructions:")
    print("- Look LEFT, RIGHT, CENTER to test gaze detection")
    print("- BLINK to test blink detection")
    print("- Press 'q' to quit")
    print("- Press 's' to save a screenshot")
    print("\n🎬 Starting camera feed...")
    
    frame_count = 0
    fps_start_time = time.time()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Error: Could not read frame")
            break
        
        # Process frame with gaze tracking
        gaze.refresh(frame)
        
        # Calculate FPS
        frame_count += 1
        if frame_count % 30 == 0:  # Update FPS every 30 frames
            fps = 30 / (time.time() - fps_start_time)
            fps_start_time = time.time()
            print(f"📊 FPS: {fps:.1f}")
        
        # Get gaze data
        horizontal_ratio = gaze.horizontal_ratio()
        vertical_ratio = gaze.vertical_ratio()
        is_blinking = gaze.is_blinking()
        is_left = gaze.is_left()
        is_right = gaze.is_right()
        is_center = gaze.is_center()
        
        # Get pupil coordinates
        left_pupil = gaze.pupil_left_coords()
        right_pupil = gaze.pupil_right_coords()
        
        # Draw gaze information on frame
        height, width = frame.shape[:2]
        
        # Draw gaze direction
        gaze_x = int(horizontal_ratio * width)
        gaze_y = int(vertical_ratio * height)
        cv2.circle(frame, (gaze_x, gaze_y), 10, (0, 255, 0), 2)
        
        # Draw direction indicators
        if is_left:
            cv2.putText(frame, "LEFT", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        elif is_right:
            cv2.putText(frame, "RIGHT", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        elif is_center:
            cv2.putText(frame, "CENTER", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        # Draw blink indicator
        if is_blinking:
            cv2.putText(frame, "BLINKING", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
        
        # Draw pupil coordinates
        if left_pupil:
            cv2.circle(frame, left_pupil, 5, (255, 0, 0), -1)
            cv2.putText(frame, f"L: {left_pupil}", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
        
        if right_pupil:
            cv2.circle(frame, right_pupil, 5, (0, 255, 255), -1)
            cv2.putText(frame, f"R: {right_pupil}", (50, 170), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        
        # Draw gaze coordinates
        cv2.putText(frame, f"Gaze: ({horizontal_ratio:.2f}, {vertical_ratio:.2f})", 
                   (50, height - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Display frame
        cv2.imshow('Eye Tracking Test', frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("\n👋 Quitting...")
            break
        elif key == ord('s'):
            filename = f"gaze_test_{int(time.time())}.jpg"
            cv2.imwrite(filename, frame)
            print(f"📸 Screenshot saved: {filename}")
        
        # Print gaze data every 30 frames (about 1 second)
        if frame_count % 30 == 0:
            print(f"👁️  Gaze: H={horizontal_ratio:.2f}, V={vertical_ratio:.2f}, Blink={is_blinking}")
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Test completed")

def test_without_camera():
    """Test gaze tracking without camera (just initialization)."""
    print("🧪 Testing MediaPipe initialization...")
    
    try:
        gaze = MediaPipeGazeTracking()
        print("✅ MediaPipe gaze tracking initialized successfully")
        
        # Create a dummy frame to test methods
        dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        gaze.refresh(dummy_frame)
        
        print("✅ All methods available:")
        print(f"  - horizontal_ratio(): {gaze.horizontal_ratio()}")
        print(f"  - vertical_ratio(): {gaze.vertical_ratio()}")
        print(f"  - is_blinking(): {gaze.is_blinking()}")
        print(f"  - is_left(): {gaze.is_left()}")
        print(f"  - is_right(): {gaze.is_right()}")
        print(f"  - is_center(): {gaze.is_center()}")
        print(f"  - pupil_left_coords(): {gaze.pupil_left_coords()}")
        print(f"  - pupil_right_coords(): {gaze.pupil_right_coords()}")
        print("\n🎯 MediaPipe gaze tracking is working!")
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    print("🎯 Eye Tracking Test Script")
    print("=" * 50)
    
    # First test initialization
    if test_without_camera():
        print("\n" + "=" * 50)
        print("📹 Do you want to test with camera? (y/n)")
        choice = input().lower().strip()
        
        if choice == 'y':
            test_gaze_tracking()
        else:
            print("✅ MediaPipe gaze tracking is ready!")
    else:
        print("❌ MediaPipe gaze tracking failed to initialize")
