"""
Pytest configuration and fixtures for GazeTrack tests.
"""
import pytest
import asyncio
from fastapi.testclient import TestClient
from httpx import AsyncClient
import json
import base64
import numpy as np
from PIL import Image
from io import BytesIO

from backend.app.main import app


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
async def async_client():
    """Create an async test client for the FastAPI app."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_calibration_data():
    """Sample calibration data for testing."""
    return {
        "device_id": "test_device_001",
        "orientation": "portrait",
        "calibration_matrix": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        "screen_bounds": [0, 0, 1920, 1080]
    }


@pytest.fixture
def sample_suggest_request():
    """Sample word suggestion request data."""
    return {
        "context": "Hello world, I want to",
        "k": 5
    }


@pytest.fixture
def sample_frame_data():
    """Generate sample frame data for testing."""
    # Create a simple test image
    img = Image.new('RGB', (640, 480), color='red')
    buffer = BytesIO()
    img.save(buffer, format='JPEG')
    frame_bytes = buffer.getvalue()
    
    # Encode as base64
    frame_b64 = base64.b64encode(frame_bytes).decode('utf-8')
    
    return {
        "type": "frame",
        "data": frame_b64
    }


@pytest.fixture
def sample_websocket_message():
    """Sample WebSocket message for testing."""
    return {
        "type": "ping",
        "timestamp": 1234567890.0
    }


@pytest.fixture
def mock_gaze_result():
    """Mock gaze tracking result."""
    return {
        "x": 0.5,
        "y": 0.5,
        "blink": False,
        "left": False,
        "right": False,
        "center": True,
        "confidence": 0.8,
        "fps": 30.0,
        "frame_count": 100,
        "timestamp": 1234567890.0
    }
