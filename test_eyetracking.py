#!/usr/bin/env python3
"""
Standalone eye tracking test script.
Tests MediaPipe gaze tracking with webcam input.
"""

import cv2
import numpy as np
import time
import sys
import os

# Add the backend app to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend', 'app'))

try:
    from gaze_mediapipe import MediaPipeGazeTracking
    print("✅ MediaPipe gaze tracking imported successfully!")
except ImportError as e:
    print(f"❌ Failed to import MediaPipe gaze tracking: {e}")
    sys.exit(1)

def test_eyetracking():
    """Test eye tracking with webcam input."""
    print("🎯 Starting Eye Tracking Test...")
    print("Press 'q' to quit, 's' to save screenshot")
    
    # Initialize MediaPipe gaze tracking
    gaze_tracker = MediaPipeGazeTracking()
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Error: Could not open webcam!")
        return
    
    print("📹 Webcam opened successfully!")
    print("👁️  Look at the camera and move your eyes around...")
    
    frame_count = 0
    start_time = time.time()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Error: Could not read frame from webcam!")
            break
        
        # Flip frame horizontally for mirror effect
        frame = cv2.flip(frame, 1)
        
        # Process frame with gaze tracking
        gaze_tracker.refresh(frame)
        
        # Get gaze information
        horizontal_ratio = gaze_tracker.horizontal_ratio()
        vertical_ratio = gaze_tracker.vertical_ratio()
        is_blinking = gaze_tracker.is_blinking()
        is_left = gaze_tracker.is_left()
        is_right = gaze_tracker.is_right()
        is_center = gaze_tracker.is_center()
        
        # Get pupil coordinates
        left_pupil = gaze_tracker.pupil_left_coords()
        right_pupil = gaze_tracker.pupil_right_coords()
        
        # Calculate FPS
        frame_count += 1
        if frame_count % 30 == 0:  # Update FPS every 30 frames
            elapsed = time.time() - start_time
            fps = frame_count / elapsed
            start_time = time.time()
            frame_count = 0
        
        # Draw gaze information on frame
        height, width = frame.shape[:2]
        
        # Draw gaze direction indicator
        if is_left:
            cv2.putText(frame, "LOOKING LEFT", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        elif is_right:
            cv2.putText(frame, "LOOKING RIGHT", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
        elif is_center:
            cv2.putText(frame, "LOOKING CENTER", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "NO FACE DETECTED", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        
        # Draw blinking indicator
        if is_blinking:
            cv2.putText(frame, "BLINKING", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
        
        # Draw gaze coordinates
        cv2.putText(frame, f"Gaze X: {horizontal_ratio:.3f}", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, f"Gaze Y: {vertical_ratio:.3f}", (50, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Draw pupil coordinates
        if left_pupil:
            cv2.circle(frame, left_pupil, 5, (0, 255, 0), -1)
            cv2.putText(frame, f"L: {left_pupil}", (50, 210), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        if right_pupil:
            cv2.circle(frame, right_pupil, 5, (0, 255, 0), -1)
            cv2.putText(frame, f"R: {right_pupil}", (50, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Draw gaze crosshair
        crosshair_x = int(horizontal_ratio * width)
        crosshair_y = int(vertical_ratio * height)
        cv2.line(frame, (crosshair_x - 20, crosshair_y), (crosshair_x + 20, crosshair_y), (0, 255, 255), 2)
        cv2.line(frame, (crosshair_x, crosshair_y - 20), (crosshair_x, crosshair_y + 20), (0, 255, 255), 2)
        
        # Draw instructions
        cv2.putText(frame, "Press 'q' to quit, 's' to save screenshot", (10, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Show frame
        cv2.imshow('Eye Tracking Test', frame)
        
        # Handle key presses
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            # Save screenshot
            timestamp = int(time.time())
            filename = f"eyetracking_test_{timestamp}.jpg"
            cv2.imwrite(filename, frame)
            print(f"📸 Screenshot saved as {filename}")
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    print("👋 Eye tracking test completed!")

def test_without_webcam():
    """Test eye tracking with a sample image."""
    print("🖼️  Testing with sample image...")
    
    # Create a simple test image
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    test_image[:] = (50, 50, 50)  # Dark gray background
    
    # Add some text
    cv2.putText(test_image, "Test Image for Eye Tracking", (100, 200), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    cv2.putText(test_image, "No face detected - will use fallback", (100, 250), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    # Initialize gaze tracker
    gaze_tracker = MediaPipeGazeTracking()
    
    # Process the test image
    gaze_tracker.refresh(test_image)
    
    # Get results
    horizontal_ratio = gaze_tracker.horizontal_ratio()
    vertical_ratio = gaze_tracker.vertical_ratio()
    is_blinking = gaze_tracker.is_blinking()
    
    print(f"📊 Test Results:")
    print(f"   Horizontal ratio: {horizontal_ratio:.3f}")
    print(f"   Vertical ratio: {vertical_ratio:.3f}")
    print(f"   Is blinking: {is_blinking}")
    print(f"   Looking left: {gaze_tracker.is_left()}")
    print(f"   Looking right: {gaze_tracker.is_right()}")
    print(f"   Looking center: {gaze_tracker.is_center()}")
    
    # Save test image
    cv2.imwrite("test_image.jpg", test_image)
    print("💾 Test image saved as 'test_image.jpg'")

if __name__ == "__main__":
    print("🔬 Eye Tracking Test Suite")
    print("=" * 50)
    
    # Test 1: Without webcam (using test image)
    test_without_webcam()
    print()
    
    # Test 2: With webcam (if available)
    print("Do you want to test with webcam? (y/n): ", end="")
    try:
        choice = input().lower().strip()
        if choice == 'y':
            test_eyetracking()
        else:
            print("Skipping webcam test.")
    except KeyboardInterrupt:
        print("\nTest interrupted by user.")
    
    print("✅ All tests completed!")
