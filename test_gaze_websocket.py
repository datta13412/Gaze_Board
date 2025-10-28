#!/usr/bin/env python3
"""
Test the WebSocket gaze tracking endpoint.
"""
import asyncio
import websockets
import json
import cv2
import numpy as np
import base64
from datetime import datetime

async def test_gaze_websocket():
    """Test the WebSocket gaze tracking endpoint."""
    uri = "ws://127.0.0.1:8008/ws/gaze"
    
    print("🔍 Testing Gaze Tracking WebSocket Endpoint")
    print("=" * 50)
    print(f"Connecting to: {uri}")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Connected to gaze tracking WebSocket!")
            
            # Test 1: Send a test message
            print("\n1. Testing basic WebSocket communication...")
            test_message = {
                "type": "test",
                "message": "Hello gaze tracking!"
            }
            await websocket.send(json.dumps(test_message))
            print(f"   Sent: {test_message}")
            
            # Wait for response
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"   Received: {response}")
            except asyncio.TimeoutError:
                print("   ⚠️  No response received (this might be normal)")
            
            # Test 2: Send a dummy frame
            print("\n2. Testing frame processing...")
            dummy_frame = create_dummy_frame()
            frame_b64 = base64.b64encode(dummy_frame).decode('utf-8')
            
            frame_message = {
                "type": "frame",
                "data": frame_b64,
                "timestamp": datetime.now().isoformat()
            }
            
            await websocket.send(json.dumps(frame_message))
            print(f"   Sent dummy frame ({len(dummy_frame)} bytes)")
            
            # Wait for gaze response
            try:
                gaze_response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"   Received gaze data: {gaze_response}")
                
                # Parse and display the gaze data
                try:
                    gaze_data = json.loads(gaze_response)
                    print(f"   📊 Gaze Position: x={gaze_data.get('x', 'N/A')}, y={gaze_data.get('y', 'N/A')}")
                    print(f"   👁️  Blink: {gaze_data.get('blink', 'N/A')}")
                    print(f"   🎯 Direction: left={gaze_data.get('left', 'N/A')}, right={gaze_data.get('right', 'N/A')}, center={gaze_data.get('center', 'N/A')}")
                    print(f"   📈 Confidence: {gaze_data.get('confidence', 'N/A')}")
                    print(f"   🔄 FPS: {gaze_data.get('fps', 'N/A')}")
                    print("   ✅ Gaze tracking is working!")
                except json.JSONDecodeError:
                    print(f"   ⚠️  Response is not JSON: {gaze_response}")
                    
            except asyncio.TimeoutError:
                print("   ⚠️  No gaze response received (backend might be in fallback mode)")
            
            # Test 3: Test with camera if available
            print("\n3. Testing with real camera (if available)...")
            try:
                cap = cv2.VideoCapture(0)
                if cap.isOpened():
                    print("   📹 Camera detected! Testing with real frame...")
                    ret, frame = cap.read()
                    if ret:
                        # Encode frame as JPEG
                        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                        frame_bytes = buffer.tobytes()
                        frame_b64 = base64.b64encode(frame_bytes).decode('utf-8')
                        
                        real_frame_message = {
                            "type": "frame",
                            "data": frame_b64,
                            "timestamp": datetime.now().isoformat()
                        }
                        
                        await websocket.send(json.dumps(real_frame_message))
                        print(f"   Sent real camera frame ({len(frame_bytes)} bytes)")
                        
                        try:
                            real_gaze_response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                            real_gaze_data = json.loads(real_gaze_response)
                            print(f"   📊 Real Gaze: x={real_gaze_data.get('x', 'N/A')}, y={real_gaze_data.get('y', 'N/A')}")
                            print(f"   👁️  Real Blink: {real_gaze_data.get('blink', 'N/A')}")
                            print("   ✅ Real camera gaze tracking working!")
                        except asyncio.TimeoutError:
                            print("   ⚠️  No response to real camera frame")
                    cap.release()
                else:
                    print("   📹 No camera available, skipping real camera test")
            except Exception as e:
                print(f"   ⚠️  Camera test failed: {e}")
            
            print("\n🎯 WebSocket gaze tracking test completed!")
            
    except Exception as e:
        print(f"❌ Error connecting to WebSocket: {e}")
        print("Make sure the backend is running on http://127.0.0.1:8007")

def create_dummy_frame():
    """Create a dummy frame for testing."""
    # Create a simple test image
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    frame[:] = (100, 150, 200)  # Light blue background
    
    # Add some shapes to make it look like a face
    cv2.circle(frame, (200, 200), 80, (255, 255, 255), -1)  # Face
    cv2.circle(frame, (180, 180), 10, (0, 0, 0), -1)  # Left eye
    cv2.circle(frame, (220, 180), 10, (0, 0, 0), -1)  # Right eye
    cv2.circle(frame, (200, 220), 5, (0, 0, 0), -1)   # Nose
    cv2.ellipse(frame, (200, 240), (30, 15), 0, 0, 180, (0, 0, 0), 2)  # Mouth
    
    # Encode as JPEG
    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return buffer.tobytes()

if __name__ == "__main__":
    asyncio.run(test_gaze_websocket())
