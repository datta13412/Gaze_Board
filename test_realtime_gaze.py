#!/usr/bin/env python3
"""
Real-time gaze tracking test using the backend WebSocket.
"""
import asyncio
import websockets
import json
import cv2
import base64
from datetime import datetime

async def realtime_gaze_test():
    """Test real-time gaze tracking with camera."""
    uri = "ws://127.0.0.1:8007/ws/gaze"
    
    print("🎥 Real-Time Gaze Tracking Test")
    print("=" * 40)
    print("Press 'q' to quit, 's' to save frame")
    
    # Connect to WebSocket
    try:
        websocket = await websockets.connect(uri)
        print("✅ Connected to gaze tracking WebSocket!")
    except Exception as e:
        print(f"❌ Failed to connect: {e}")
        return
    
    # Open camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot open camera")
        return
    
    print("📹 Camera opened. Starting gaze tracking...")
    print("Look at different parts of the screen to test gaze tracking!")
    
    frame_count = 0
    last_gaze_data = None
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            # Resize frame for faster processing
            frame = cv2.resize(frame, (640, 480))
            
            # Encode frame as JPEG
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            frame_bytes = buffer.tobytes()
            frame_b64 = base64.b64encode(frame_bytes).decode('utf-8')
            
            # Send frame to backend
            frame_message = {
                "type": "frame",
                "data": frame_b64,
                "timestamp": datetime.now().isoformat()
            }
            
            try:
                await websocket.send(json.dumps(frame_message))
                
                # Try to receive gaze data (non-blocking)
                try:
                    gaze_response = await asyncio.wait_for(websocket.recv(), timeout=0.1)
                    gaze_data = json.loads(gaze_response)
                    last_gaze_data = gaze_data
                except asyncio.TimeoutError:
                    pass  # No new gaze data, use last known data
                    
            except Exception as e:
                print(f"WebSocket error: {e}")
                break
            
            # Display frame with gaze information
            display_frame = frame.copy()
            
            if last_gaze_data:
                # Draw gaze position
                gaze_x = last_gaze_data.get('x', 0.5)
                gaze_y = last_gaze_data.get('y', 0.5)
                
                # Convert normalized coordinates to pixel coordinates
                gaze_pixel_x = int(gaze_x * frame.shape[1])
                gaze_pixel_y = int(gaze_y * frame.shape[0])
                
                # Draw gaze point
                cv2.circle(display_frame, (gaze_pixel_x, gaze_pixel_y), 10, (0, 255, 0), -1)
                cv2.circle(display_frame, (gaze_pixel_x, gaze_pixel_y), 20, (0, 255, 0), 2)
                
                # Draw gaze information
                info_text = [
                    f"Gaze: ({gaze_x:.2f}, {gaze_y:.2f})",
                    f"Blink: {last_gaze_data.get('blink', 'N/A')}",
                    f"Direction: {'Left' if last_gaze_data.get('left') else 'Right' if last_gaze_data.get('right') else 'Center'}",
                    f"FPS: {last_gaze_data.get('fps', 0):.1f}",
                    f"Frame: {frame_count}"
                ]
                
                for i, text in enumerate(info_text):
                    cv2.putText(display_frame, text, (10, 30 + i * 25), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                    cv2.putText(display_frame, text, (10, 30 + i * 25), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
            else:
                cv2.putText(display_frame, "Waiting for gaze data...", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            # Show frame
            cv2.imshow('Gaze Tracking Test', display_frame)
            
            # Handle key presses
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s') and last_gaze_data:
                # Save current frame with gaze data
                filename = f"gaze_frame_{frame_count}.jpg"
                cv2.imwrite(filename, display_frame)
                print(f"💾 Saved frame: {filename}")
                print(f"   Gaze data: {last_gaze_data}")
    
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user")
    
    finally:
        # Cleanup
        cap.release()
        cv2.destroyAllWindows()
        await websocket.close()
        print("🔌 Disconnected from WebSocket")

if __name__ == "__main__":
    asyncio.run(realtime_gaze_test())
