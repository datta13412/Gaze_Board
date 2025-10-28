#!/usr/bin/env python3
"""
Test script for the GazeTrack backend endpoints.
Run this to test all backend functionality without starting uvicorn.
"""
import asyncio
import json
from fastapi.testclient import TestClient
from backend.app.main import app

def test_backend():
    """Test all backend endpoints."""
    client = TestClient(app)
    
    print("Testing GazeTrack Backend Endpoints")
    print("=" * 50)
    
    # Test 1: Root endpoint
    print("\n1. Testing Root Endpoint (GET /)")
    response = client.get("/")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Test 2: Health check
    print("\n2. Testing Health Check (GET /health)")
    response = client.get("/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Test 3: Word suggestions
    print("\n3. Testing Word Suggestions (POST /lm/suggest)")
    suggest_data = {
        "context": "Hello world, I want to",
        "k": 3
    }
    response = client.post("/lm/suggest", json=suggest_data)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Test 4: Store calibration
    print("\n4. Testing Store Calibration (POST /calibration)")
    calibration_data = {
        "device_id": "test_device_001",
        "orientation": "portrait",
        "calibration_matrix": [[1.0, 0.0], [0.0, 1.0]],
        "screen_bounds": [0, 0, 1920, 1080]
    }
    response = client.post("/calibration", json=calibration_data)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Test 5: Get calibration
    print("\n5. Testing Get Calibration (GET /calibration/test_device_001)")
    response = client.get("/calibration/test_device_001")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Test 6: List calibrations
    print("\n6. Testing List Calibrations (GET /calibrations)")
    response = client.get("/calibrations")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    print("\n✅ Backend testing completed!")
    print("=" * 50)

if __name__ == "__main__":
    test_backend()
