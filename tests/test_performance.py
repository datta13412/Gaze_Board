"""
Performance and load testing for GazeTrack backend.
"""
import pytest
import time
import threading
import asyncio
import concurrent.futures
from fastapi.testclient import TestClient
from httpx import AsyncClient
import statistics


class TestEndpointPerformance:
    """Performance tests for individual endpoints."""
    
    def test_health_endpoint_performance(self, client):
        """Test health endpoint response time."""
        response_times = []
        
        for _ in range(10):
            start_time = time.time()
            response = client.get("/health")
            end_time = time.time()
            
            assert response.status_code == 200
            response_times.append(end_time - start_time)
        
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)
        
        # Health endpoint should be very fast
        assert avg_response_time < 0.1  # Less than 100ms average
        assert max_response_time < 0.5  # Less than 500ms maximum
    
    def test_suggest_endpoint_performance(self, client):
        """Test suggest endpoint response time."""
        response_times = []
        
        test_contexts = [
            "Hello world",
            "The quick brown fox",
            "I want to go to",
            "This is a test",
            "Machine learning is"
        ]
        
        for context in test_contexts:
            start_time = time.time()
            response = client.post("/lm/suggest", json={"context": context, "k": 5})
            end_time = time.time()
            
            assert response.status_code == 200
            response_times.append(end_time - start_time)
        
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)
        
        # Suggest endpoint should be reasonably fast
        assert avg_response_time < 2.0  # Less than 2 seconds average
        assert max_response_time < 5.0  # Less than 5 seconds maximum
    
    def test_calibration_endpoint_performance(self, client):
        """Test calibration endpoints performance."""
        # Test store calibration performance
        calibration_data = {
            "device_id": "perf_test_device",
            "orientation": "portrait",
            "calibration_matrix": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
            "screen_bounds": [0, 0, 1920, 1080]
        }
        
        start_time = time.time()
        response = client.post("/calibration", json=calibration_data)
        end_time = time.time()
        
        assert response.status_code == 200
        store_time = end_time - start_time
        assert store_time < 1.0  # Less than 1 second
        
        # Test get calibration performance
        start_time = time.time()
        response = client.get(f"/calibration/{calibration_data['device_id']}")
        end_time = time.time()
        
        assert response.status_code == 200
        get_time = end_time - start_time
        assert get_time < 0.5  # Less than 500ms
        
        # Test list calibrations performance
        start_time = time.time()
        response = client.get("/calibrations")
        end_time = time.time()
        
        assert response.status_code == 200
        list_time = end_time - start_time
        assert list_time < 1.0  # Less than 1 second


class TestConcurrentLoad:
    """Tests for concurrent request handling."""
    
    def test_concurrent_health_requests(self, client):
        """Test handling of concurrent health check requests."""
        def make_health_request():
            start_time = time.time()
            response = client.get("/health")
            end_time = time.time()
            return {
                "status_code": response.status_code,
                "response_time": end_time - start_time
            }
        
        # Make 20 concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_health_request) for _ in range(20)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All requests should succeed
        assert len(results) == 20
        assert all(result["status_code"] == 200 for result in results)
        
        # Response times should be reasonable
        response_times = [result["response_time"] for result in results]
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)
        
        assert avg_response_time < 0.5  # Less than 500ms average
        assert max_response_time < 2.0  # Less than 2 seconds maximum
    
    def test_concurrent_suggest_requests(self, client):
        """Test handling of concurrent suggest requests."""
        def make_suggest_request(context):
            start_time = time.time()
            response = client.post("/lm/suggest", json={"context": context, "k": 5})
            end_time = time.time()
            return {
                "status_code": response.status_code,
                "response_time": end_time - start_time,
                "context": context
            }
        
        # Make 10 concurrent requests with different contexts
        contexts = [f"Test context {i}" for i in range(10)]
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_suggest_request, context) for context in contexts]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All requests should succeed
        assert len(results) == 10
        assert all(result["status_code"] == 200 for result in results)
        
        # Response times should be reasonable
        response_times = [result["response_time"] for result in results]
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)
        
        assert avg_response_time < 3.0  # Less than 3 seconds average
        assert max_response_time < 10.0  # Less than 10 seconds maximum
    
    def test_concurrent_calibration_requests(self, client):
        """Test handling of concurrent calibration requests."""
        def make_calibration_request(device_id):
            calibration_data = {
                "device_id": device_id,
                "orientation": "portrait",
                "calibration_matrix": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
                "screen_bounds": [0, 0, 1920, 1080]
            }
            
            start_time = time.time()
            response = client.post("/calibration", json=calibration_data)
            end_time = time.time()
            
            return {
                "status_code": response.status_code,
                "response_time": end_time - start_time,
                "device_id": device_id
            }
        
        # Make 5 concurrent calibration requests
        device_ids = [f"concurrent_device_{i}" for i in range(5)]
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_calibration_request, device_id) for device_id in device_ids]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All requests should succeed
        assert len(results) == 5
        assert all(result["status_code"] == 200 for result in results)
        
        # Response times should be reasonable
        response_times = [result["response_time"] for result in results]
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)
        
        assert avg_response_time < 1.0  # Less than 1 second average
        assert max_response_time < 2.0  # Less than 2 seconds maximum


class TestMemoryUsage:
    """Tests for memory usage and potential leaks."""
    
    def test_memory_usage_health_endpoint(self, client):
        """Test memory usage with repeated health endpoint calls."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # Make many health endpoint calls
        for _ in range(100):
            response = client.get("/health")
            assert response.status_code == 200
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 50MB)
        assert memory_increase < 50 * 1024 * 1024  # 50MB
    
    def test_memory_usage_suggest_endpoint(self, client):
        """Test memory usage with repeated suggest endpoint calls."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # Make many suggest endpoint calls
        contexts = [f"Test context {i}" for i in range(50)]
        for context in contexts:
            response = client.post("/lm/suggest", json={"context": context, "k": 5})
            assert response.status_code == 200
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 100MB for ML operations)
        assert memory_increase < 100 * 1024 * 1024  # 100MB


class TestStressTesting:
    """Stress tests for the backend."""
    
    def test_rapid_requests_stress(self, client):
        """Test rapid succession of requests."""
        start_time = time.time()
        
        # Make 100 rapid requests
        for i in range(100):
            if i % 3 == 0:
                response = client.get("/health")
                assert response.status_code == 200
            elif i % 3 == 1:
                response = client.post("/lm/suggest", json={"context": f"Stress test {i}", "k": 3})
                assert response.status_code == 200
            else:
                response = client.get("/calibrations")
                assert response.status_code == 200
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Should handle 100 requests in reasonable time
        assert total_time < 30.0  # Less than 30 seconds for 100 requests
    
    def test_large_payload_stress(self, client):
        """Test handling of large payloads."""
        # Test with large context
        large_context = "This is a very long context. " * 1000  # ~30KB context
        
        start_time = time.time()
        response = client.post("/lm/suggest", json={"context": large_context, "k": 5})
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        
        # Should handle large payloads reasonably
        assert response_time < 10.0  # Less than 10 seconds
    
    def test_mixed_workload_stress(self, client):
        """Test mixed workload with different endpoint types."""
        def mixed_workload():
            results = []
            
            # Mix of different request types
            for i in range(20):
                if i % 4 == 0:
                    response = client.get("/health")
                    results.append(response.status_code)
                elif i % 4 == 1:
                    response = client.post("/lm/suggest", json={"context": f"Mixed workload {i}", "k": 3})
                    results.append(response.status_code)
                elif i % 4 == 2:
                    response = client.get("/calibrations")
                    results.append(response.status_code)
                else:
                    calibration_data = {
                        "device_id": f"stress_device_{i}",
                        "orientation": "portrait",
                        "calibration_matrix": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
                        "screen_bounds": [0, 0, 1920, 1080]
                    }
                    response = client.post("/calibration", json=calibration_data)
                    results.append(response.status_code)
            
            return results
        
        start_time = time.time()
        results = mixed_workload()
        end_time = time.time()
        
        # All requests should succeed
        assert len(results) == 20
        assert all(status == 200 for status in results)
        
        total_time = end_time - start_time
        assert total_time < 20.0  # Less than 20 seconds for mixed workload
