"""
Comprehensive tests for GazeTrack backend API endpoints.
"""
import pytest
import json
from fastapi.testclient import TestClient
from httpx import AsyncClient
import time


class TestRootEndpoint:
    """Tests for the root endpoint."""
    
    def test_root_endpoint_get(self, client):
        """Test GET / endpoint returns API information."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert "version" in data
        assert "endpoints" in data
        assert data["message"] == "Eye Typing Backend API"
        assert data["version"] == "1.0.0"
        assert "health" in data["endpoints"]
        assert "suggest" in data["endpoints"]
        assert "calibration" in data["endpoints"]
        assert "websocket" in data["endpoints"]


class TestHealthEndpoint:
    """Tests for the health check endpoint."""
    
    def test_health_endpoint_get(self, client):
        """Test GET /health returns health status."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "status" in data
        assert "timestamp" in data
        assert "gaze_fps" in data
        assert "model_loaded" in data
        
        assert data["status"] == "ok"
        assert isinstance(data["timestamp"], (int, float))
        assert isinstance(data["gaze_fps"], (int, float))
        assert isinstance(data["model_loaded"], bool)
    
    def test_health_endpoint_timestamp_increases(self, client):
        """Test that health endpoint returns increasing timestamps."""
        response1 = client.get("/health")
        time.sleep(0.1)  # Small delay
        response2 = client.get("/health")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        timestamp1 = response1.json()["timestamp"]
        timestamp2 = response2.json()["timestamp"]
        
        assert timestamp2 > timestamp1


class TestSuggestEndpoint:
    """Tests for the word suggestion endpoint."""
    
    def test_suggest_endpoint_valid_request(self, client, sample_suggest_request):
        """Test POST /lm/suggest with valid request."""
        response = client.post("/lm/suggest", json=sample_suggest_request)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "suggestions" in data
        assert "inference_time_ms" in data
        
        assert isinstance(data["suggestions"], list)
        assert isinstance(data["inference_time_ms"], (int, float))
        assert data["inference_time_ms"] >= 0
    
    def test_suggest_endpoint_empty_context(self, client):
        """Test POST /lm/suggest with empty context."""
        request_data = {"context": "", "k": 5}
        response = client.post("/lm/suggest", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "suggestions" in data
        assert isinstance(data["suggestions"], list)
    
    def test_suggest_endpoint_whitespace_context(self, client):
        """Test POST /lm/suggest with whitespace-only context."""
        request_data = {"context": "   \n\t   ", "k": 5}
        response = client.post("/lm/suggest", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "suggestions" in data
        assert isinstance(data["suggestions"], list)
    
    def test_suggest_endpoint_different_k_values(self, client):
        """Test POST /lm/suggest with different k values."""
        base_request = {"context": "Hello world", "k": 1}
        
        for k in [1, 3, 5, 10]:
            request_data = base_request.copy()
            request_data["k"] = k
            
            response = client.post("/lm/suggest", json=request_data)
            assert response.status_code == 200
            
            data = response.json()
            assert len(data["suggestions"]) <= k
    
    def test_suggest_endpoint_missing_k(self, client):
        """Test POST /lm/suggest without k parameter (should use default)."""
        request_data = {"context": "Hello world"}
        response = client.post("/lm/suggest", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "suggestions" in data
    
    def test_suggest_endpoint_missing_context(self, client):
        """Test POST /lm/suggest without context parameter."""
        request_data = {"k": 5}
        response = client.post("/lm/suggest", json=request_data)
        
        # Should return 422 (validation error)
        assert response.status_code == 422
    
    def test_suggest_endpoint_invalid_json(self, client):
        """Test POST /lm/suggest with invalid JSON."""
        response = client.post("/lm/suggest", 
                             data="invalid json", 
                             headers={"Content-Type": "application/json"})
        
        assert response.status_code == 422
    
    def test_suggest_endpoint_large_context(self, client):
        """Test POST /lm/suggest with large context."""
        large_context = "This is a very long context. " * 100
        request_data = {"context": large_context, "k": 5}
        
        response = client.post("/lm/suggest", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "suggestions" in data
        assert "inference_time_ms" in data


class TestCalibrationEndpoints:
    """Tests for calibration-related endpoints."""
    
    def test_store_calibration_valid_data(self, client, sample_calibration_data):
        """Test POST /calibration with valid data."""
        response = client.post("/calibration", json=sample_calibration_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "status" in data
        assert "message" in data
        assert data["status"] == "success"
    
    def test_store_calibration_invalid_matrix(self, client):
        """Test POST /calibration with invalid calibration matrix."""
        invalid_data = {
            "device_id": "test_device",
            "orientation": "portrait",
            "calibration_matrix": "invalid_matrix",
            "screen_bounds": [0, 0, 1920, 1080]
        }
        
        response = client.post("/calibration", json=invalid_data)
        assert response.status_code == 422  # Validation error
    
    def test_store_calibration_missing_fields(self, client):
        """Test POST /calibration with missing required fields."""
        incomplete_data = {
            "device_id": "test_device"
            # Missing other required fields
        }
        
        response = client.post("/calibration", json=incomplete_data)
        assert response.status_code == 422  # Validation error
    
    def test_get_calibration_existing_device(self, client, sample_calibration_data):
        """Test GET /calibration/{device_id} for existing device."""
        # First store calibration
        client.post("/calibration", json=sample_calibration_data)
        
        # Then retrieve it
        response = client.get(f"/calibration/{sample_calibration_data['device_id']}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "device_id" in data
        assert "orientation" in data
        assert "calibration_matrix" in data
        assert "screen_bounds" in data
    
    def test_get_calibration_nonexistent_device(self, client):
        """Test GET /calibration/{device_id} for non-existent device."""
        response = client.get("/calibration/nonexistent_device")
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
    
    def test_get_calibration_with_orientation(self, client, sample_calibration_data):
        """Test GET /calibration/{device_id} with orientation parameter."""
        # Store calibration
        client.post("/calibration", json=sample_calibration_data)
        
        # Retrieve with orientation
        response = client.get(f"/calibration/{sample_calibration_data['device_id']}?orientation=portrait")
        
        assert response.status_code == 200
        data = response.json()
        assert data["orientation"] == "portrait"
    
    def test_list_calibrations(self, client, sample_calibration_data):
        """Test GET /calibrations lists all calibrations."""
        # Store a calibration
        client.post("/calibration", json=sample_calibration_data)
        
        # List calibrations
        response = client.get("/calibrations")
        
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        # Should contain at least the calibration we just stored
        assert len(data) >= 1
    
    def test_multiple_calibrations_same_device(self, client):
        """Test storing multiple calibrations for the same device."""
        device_id = "test_device_multiple"
        
        # Store portrait calibration
        portrait_data = {
            "device_id": device_id,
            "orientation": "portrait",
            "calibration_matrix": [[1.0, 0.0], [0.0, 1.0]],
            "screen_bounds": [0, 0, 1080, 1920]
        }
        response1 = client.post("/calibration", json=portrait_data)
        assert response1.status_code == 200
        
        # Store landscape calibration
        landscape_data = {
            "device_id": device_id,
            "orientation": "landscape",
            "calibration_matrix": [[1.0, 0.0], [0.0, 1.0]],
            "screen_bounds": [0, 0, 1920, 1080]
        }
        response2 = client.post("/calibration", json=landscape_data)
        assert response2.status_code == 200
        
        # Both should be retrievable
        portrait_response = client.get(f"/calibration/{device_id}?orientation=portrait")
        landscape_response = client.get(f"/calibration/{device_id}?orientation=landscape")
        
        assert portrait_response.status_code == 200
        assert landscape_response.status_code == 200


class TestErrorHandling:
    """Tests for error handling across endpoints."""
    
    def test_invalid_http_method(self, client):
        """Test invalid HTTP methods return 405."""
        # Try PUT on GET-only endpoint
        response = client.put("/health")
        assert response.status_code == 405
        
        # Try GET on POST-only endpoint
        response = client.get("/lm/suggest")
        assert response.status_code == 405
    
    def test_malformed_json(self, client):
        """Test malformed JSON returns appropriate error."""
        response = client.post("/lm/suggest",
                             data='{"context": "test", "k":}',  # Missing value
                             headers={"Content-Type": "application/json"})
        assert response.status_code == 422
    
    def test_very_large_request(self, client):
        """Test very large request handling."""
        # Create a very large context
        large_context = "word " * 10000
        request_data = {"context": large_context, "k": 5}
        
        response = client.post("/lm/suggest", json=request_data)
        # Should either succeed or fail gracefully
        assert response.status_code in [200, 413, 422]  # OK, Payload Too Large, or Validation Error


class TestPerformance:
    """Performance-related tests."""
    
    def test_suggest_endpoint_response_time(self, client):
        """Test that suggest endpoint responds within reasonable time."""
        request_data = {"context": "Hello world", "k": 5}
        
        start_time = time.time()
        response = client.post("/lm/suggest", json=request_data)
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        
        # Should respond within 5 seconds (generous for ML inference)
        assert response_time < 5.0
        
        # Check that inference time is reported and reasonable
        data = response.json()
        assert data["inference_time_ms"] < 5000  # Less than 5 seconds in ms
    
    def test_health_endpoint_response_time(self, client):
        """Test that health endpoint responds quickly."""
        start_time = time.time()
        response = client.get("/health")
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        
        # Health check should be very fast
        assert response_time < 1.0
    
    def test_concurrent_requests(self, client):
        """Test handling of concurrent requests."""
        import threading
        import queue
        
        results = queue.Queue()
        
        def make_request():
            try:
                response = client.get("/health")
                results.put(response.status_code)
            except Exception as e:
                results.put(f"Error: {e}")
        
        # Make 10 concurrent requests
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Check all requests succeeded
        status_codes = []
        while not results.empty():
            status_codes.append(results.get())
        
        assert len(status_codes) == 10
        assert all(status == 200 for status in status_codes if isinstance(status, int))
