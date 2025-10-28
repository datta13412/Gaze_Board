# GazeTrack Backend Testing Guide

This document provides comprehensive information about testing the GazeTrack backend API.

## Overview

The GazeTrack backend includes a comprehensive test suite covering:
- API endpoint functionality
- WebSocket real-time communication
- Performance and load testing
- Error handling and edge cases

## Test Structure

```
tests/
├── __init__.py                 # Test package initialization
├── conftest.py                 # Pytest fixtures and configuration
├── test_api_endpoints.py       # API endpoint tests
├── test_websocket.py           # WebSocket functionality tests
└── test_performance.py         # Performance and load tests
```

## Prerequisites

### Windows Requirements

1. **Python 3.11+** - Install from [python.org](https://www.python.org/downloads/windows/)
2. **Virtual Environment** - Created automatically by `run_windows.ps1`
3. **Visual Studio Build Tools** (for native dependencies like dlib)
   - Download from [Microsoft](https://visualstudio.microsoft.com/downloads/#build-tools-for-visual-studio-2022)

### Test Dependencies

The following packages are automatically installed when running tests:
- `pytest` - Test framework
- `pytest-asyncio` - Async test support
- `pytest-cov` - Coverage reporting
- `httpx` - HTTP client for testing
- `websockets` - WebSocket testing support

## Running Tests

### Quick Start (Windows)

1. **Setup Environment:**
   ```powershell
   .\run_windows.ps1
   ```

2. **Run All Tests:**
   ```powershell
   .\run_tests.ps1
   ```

### Test Categories

#### API Endpoint Tests
```powershell
.\run_tests.ps1 --api
```
Tests all REST API endpoints:
- `GET /` - Root endpoint
- `GET /health` - Health check
- `POST /lm/suggest` - Word suggestions
- `POST /calibration` - Store calibration
- `GET /calibration/{device_id}` - Get calibration
- `GET /calibrations` - List calibrations

#### WebSocket Tests
```powershell
.\run_tests.ps1 --websocket
```
Tests WebSocket functionality:
- Connection establishment
- Ping-pong messaging
- Frame processing
- Error handling
- Performance under load

#### Performance Tests
```powershell
.\run_tests.ps1 --performance
```
Tests performance characteristics:
- Response time benchmarks
- Concurrent request handling
- Memory usage
- Stress testing

#### Unit Tests
```powershell
.\run_tests.ps1 --unit
```
Tests individual components without external dependencies.

### Advanced Options

#### Verbose Output
```powershell
.\run_tests.ps1 --verbose
```

#### Coverage Report
```powershell
.\run_tests.ps1 --coverage
```
Generates HTML coverage report in `htmlcov/index.html`

#### Parallel Execution
```powershell
.\run_tests.ps1 --parallel
```
Runs tests in parallel for faster execution (requires `pytest-xdist`)

#### Combined Options
```powershell
.\run_tests.ps1 --api --verbose --coverage
```

## Test Details

### API Endpoint Tests

#### Health Endpoint (`/health`)
- ✅ Returns correct status information
- ✅ Includes timestamp and FPS data
- ✅ Handles concurrent requests
- ✅ Response time < 100ms average

#### Word Suggestions (`/lm/suggest`)
- ✅ Processes valid text contexts
- ✅ Handles empty/whitespace contexts
- ✅ Returns appropriate number of suggestions
- ✅ Handles large contexts
- ✅ Response time < 2 seconds average

#### Calibration Endpoints
- ✅ Store calibration data
- ✅ Retrieve calibration by device ID
- ✅ List all calibrations
- ✅ Handle multiple orientations per device
- ✅ Error handling for invalid data

### WebSocket Tests

#### Connection Management
- ✅ Establish WebSocket connections
- ✅ Handle multiple concurrent connections
- ✅ Graceful connection closing
- ✅ Error handling for invalid endpoints

#### Message Handling
- ✅ Ping-pong message exchange
- ✅ Frame processing with image data
- ✅ Invalid JSON handling
- ✅ Unknown message type handling

#### Performance
- ✅ Message throughput testing
- ✅ Frame processing performance
- ✅ Large message handling

### Performance Tests

#### Response Time Benchmarks
- Health endpoint: < 100ms average
- Suggest endpoint: < 2 seconds average
- Calibration endpoints: < 1 second average

#### Concurrent Load Testing
- 20 concurrent health requests
- 10 concurrent suggest requests
- 5 concurrent calibration requests

#### Memory Usage
- Health endpoint: < 50MB increase
- Suggest endpoint: < 100MB increase

#### Stress Testing
- 100 rapid mixed requests
- Large payload handling
- Mixed workload scenarios

## Test Configuration

### pytest.ini
The `pytest.ini` file contains:
- Test discovery patterns
- Marker definitions
- Execution options
- Coverage configuration

### Environment Variables
Tests use these environment variables:
- `PYTHONPATH` - Set to project root
- `PYTHONUNBUFFERED=1` - Unbuffered output
- `TESTING=true` - Indicates test environment

## Troubleshooting

### Common Issues

#### 1. Import Errors
```
ImportError: No module named 'backend.app.main'
```
**Solution:** Ensure `PYTHONPATH` is set correctly and virtual environment is activated.

#### 2. WebSocket Connection Errors
```
WebSocket connection failed
```
**Solution:** Check that the backend is not running on the same port during tests.

#### 3. Performance Test Failures
```
AssertionError: Response time too high
```
**Solution:** 
- Check system resources (CPU, memory)
- Close other applications
- Consider test environment limitations

#### 4. Coverage Report Not Generated
```
No coverage report found
```
**Solution:** Ensure `pytest-cov` is installed and `--coverage` flag is used.

### Debug Mode

Run tests with maximum verbosity:
```powershell
.\run_tests.ps1 --verbose --api
```

Check individual test files:
```powershell
python -m pytest tests/test_api_endpoints.py::TestHealthEndpoint::test_health_endpoint_get -v
```

## Continuous Integration

### GitHub Actions (Example)
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: windows-latest
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.11
    - name: Install dependencies
      run: pip install -r requirements.txt
    - name: Run tests
      run: python -m pytest tests/ --cov=backend.app --cov-report=xml
```

### Local CI Simulation
```powershell
# Run all tests as CI would
.\run_tests.ps1 --coverage --verbose
```

## Contributing

### Adding New Tests

1. **Create test file** in `tests/` directory
2. **Follow naming convention**: `test_*.py`
3. **Use appropriate markers** for test categorization
4. **Add fixtures** in `conftest.py` if needed
5. **Update this documentation**

### Test Writing Guidelines

1. **Use descriptive test names**
2. **Test both success and failure cases**
3. **Include edge cases and error conditions**
4. **Add performance assertions where appropriate**
5. **Use fixtures for common test data**

### Example Test Structure
```python
class TestNewEndpoint:
    def test_endpoint_success_case(self, client):
        """Test endpoint with valid data."""
        response = client.get("/new-endpoint")
        assert response.status_code == 200
        assert "expected_field" in response.json()
    
    def test_endpoint_error_case(self, client):
        """Test endpoint with invalid data."""
        response = client.post("/new-endpoint", json={"invalid": "data"})
        assert response.status_code == 422
```

## Performance Benchmarks

### Target Performance Metrics

| Endpoint | Target Response Time | Concurrent Requests |
|----------|---------------------|-------------------|
| `/health` | < 100ms | 20+ |
| `/lm/suggest` | < 2s | 10+ |
| `/calibration` | < 1s | 5+ |
| WebSocket | < 50ms | 10+ |

### Memory Usage Limits

| Operation | Max Memory Increase |
|-----------|-------------------|
| Health checks | 50MB |
| Word suggestions | 100MB |
| Calibration ops | 25MB |

## Support

For issues with the test suite:
1. Check this documentation
2. Review test output with `--verbose`
3. Check system requirements
4. Create an issue with detailed error information
