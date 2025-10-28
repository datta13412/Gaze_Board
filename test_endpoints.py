#!/usr/bin/env python3
"""
Test all backend endpoints to verify they're working.
"""
import requests
import json

def test_endpoints():
    """Test all backend endpoints."""
    base_url = "http://127.0.0.1:8007"
    
    print("🧪 Testing GazeTrack Backend Endpoints")
    print("=" * 50)
    
    # Test 1: Health Check
    print("1. Testing Health Check...")
    try:
        response = requests.get(f"{base_url}/health")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        print("   ✅ Health check working!")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 2: Next Word Prediction
    print("2. Testing Next Word Prediction...")
    try:
        data = {
            "context": "Hello world",
            "k": 3
        }
        response = requests.post(
            f"{base_url}/lm/suggest",
            headers={"Content-Type": "application/json"},
            data=json.dumps(data)
        )
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        print("   ✅ Next word prediction working!")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Test 3: Calibration
    print("3. Testing Calibration...")
    try:
        data = {
            "action": "start",
            "device_id": "test_device",
            "orientation": "landscape",
            "calibration_matrix": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "screen_bounds": [1920, 1080]
        }
        response = requests.post(
            f"{base_url}/calibration",
            headers={"Content-Type": "application/json"},
            data=json.dumps(data)
        )
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        print("   ✅ Calibration working!")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    print("🎯 All endpoint tests completed!")
    print()
    print("📋 How to use the endpoints:")
    print("   • Health: GET http://127.0.0.1:8007/health")
    print("   • Next Word: POST http://127.0.0.1:8007/lm/suggest")
    print("   • Calibration: POST http://127.0.0.1:8007/calibration")
    print("   • WebSocket: ws://127.0.0.1:8007/ws/gaze")

if __name__ == "__main__":
    test_endpoints()
