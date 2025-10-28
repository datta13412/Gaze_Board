# GazeTrack Windows Setup Guide

This guide provides step-by-step instructions for setting up and running GazeTrack on Windows.

## Prerequisites

### System Requirements
- **Windows 10/11** (64-bit recommended)
- **8GB RAM minimum** (16GB recommended for ML features)
- **Python 3.11+** 
- **Visual Studio Build Tools 2019+** (for native dependencies)

### Required Software

#### 1. Python 3.11+
Download and install from [python.org](https://www.python.org/downloads/windows/):
- ✅ Check "Add Python to PATH" during installation
- ✅ Check "Install for all users" (recommended)

#### 2. Visual Studio Build Tools
Required for compiling native dependencies (dlib, gaze-tracking):
- Download from [Microsoft](https://visualstudio.microsoft.com/downloads/#build-tools-for-visual-studio-2022)
- Install with "C++ build tools" workload
- Include Windows 10/11 SDK

#### 3. Git (Optional but recommended)
Download from [git-scm.com](https://git-scm.com/download/win)

## Quick Setup

### Option 1: PowerShell Script (Recommended)
```powershell
# Clone or download the project
# Navigate to project directory
cd GazeTrack

# Run the Windows setup script
.\run_windows.ps1
```

### Option 2: Manual Setup
```powershell
# 1. Create virtual environment
python -m venv .venv

# 2. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 3. Upgrade pip
python -m pip install --upgrade pip wheel setuptools

# 4. Install dependencies
pip install -r requirements.txt

# 5. Start the backend
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### Option 3: Conda Environment
```powershell
# Create conda environment
conda env create -f environment-windows.yml

# Activate environment
conda activate GazeTrack-Windows

# Start the backend
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

## Verification

### 1. Check Installation
```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Check Python version
python --version

# Check key dependencies
python -c "import fastapi, uvicorn, numpy, cv2; print('Core dependencies OK')"
```

### 2. Run Tests
```powershell
# Run all tests
.\run_tests.ps1

# Run specific test categories
.\run_tests.ps1 --api
.\run_tests.ps1 --websocket
.\run_tests.ps1 --performance
```

### 3. Start Backend
```powershell
# Start the backend server
.\run_windows.ps1

# Or manually
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### 4. Test API
Open browser and visit:
- **API Documentation**: http://127.0.0.1:8000/docs
- **Health Check**: http://127.0.0.1:8000/health
- **Root Endpoint**: http://127.0.0.1:8000/

## Windows-Specific Optimizations

### 1. PowerShell Execution Policy
If you encounter execution policy errors:
```powershell
# Check current policy
Get-ExecutionPolicy

# Set policy for current user (recommended)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Or bypass for this session only
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process
```

### 2. Visual Studio Build Tools
If native dependencies fail to install:
1. Install Visual Studio Build Tools 2022
2. Select "C++ build tools" workload
3. Include Windows 10/11 SDK
4. Restart PowerShell/Command Prompt
5. Try installation again

### 3. Windows Defender
Add exclusions for better performance:
1. Open Windows Security
2. Go to Virus & threat protection
3. Add exclusions for:
   - Project directory
   - Python installation directory
   - Virtual environment directory

### 4. Environment Variables
Set these for optimal performance:
```powershell
# Set in PowerShell profile or system environment
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OMP_NUM_THREADS = "4"  # Adjust based on CPU cores
```

## Feature-Specific Setup

### Real Gaze Tracking
For actual eye tracking (not fallback mode):
```powershell
# Install Visual Studio Build Tools first
# Then install gaze tracking dependencies
pip install dlib==19.24.4
pip install gaze-tracking
```

### GPT-2 Word Prediction
For real AI-powered word suggestions:
```powershell
# PyTorch should be installed automatically
# Verify installation
python -c "import torch; print(f'PyTorch version: {torch.__version__}')"
python -c "import transformers; print('Transformers available')"
```

### CUDA Support (Optional)
For GPU acceleration:
1. Install CUDA Toolkit from [NVIDIA](https://developer.nvidia.com/cuda-downloads)
2. Install PyTorch with CUDA support:
```powershell
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

## Troubleshooting

### Common Issues

#### 1. Import Errors
```
ModuleNotFoundError: No module named 'backend'
```
**Solution:**
```powershell
# Ensure you're in the project directory
cd GazeTrack

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Set Python path
$env:PYTHONPATH = $PWD
```

#### 2. Native Dependency Build Errors
```
error: Microsoft Visual C++ 14.0 is required
```
**Solution:**
1. Install Visual Studio Build Tools 2022
2. Select "C++ build tools" workload
3. Restart PowerShell
4. Try installation again

#### 3. Permission Errors
```
Access is denied
```
**Solution:**
```powershell
# Run PowerShell as Administrator
# Or change execution policy
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

#### 4. Port Already in Use
```
[Errno 98] Address already in use
```
**Solution:**
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID)
taskkill /PID <PID> /F

# Or use a different port
uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
```

#### 5. Memory Issues
```
MemoryError: Unable to allocate array
```
**Solution:**
1. Close other applications
2. Increase virtual memory
3. Use smaller batch sizes in ML operations

### Performance Optimization

#### 1. Windows Performance Settings
1. Go to System Properties > Advanced > Performance Settings
2. Select "Adjust for best performance"
3. Or customize to keep only essential visual effects

#### 2. Python Performance
```powershell
# Set environment variables for better performance
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OMP_NUM_THREADS = "4"
$env:MKL_NUM_THREADS = "4"
```

#### 3. Network Optimization
```powershell
# Increase network buffer sizes
netsh int tcp set global autotuninglevel=normal
netsh int tcp set global chimney=enabled
```

## Development Workflow

### 1. Daily Development
```powershell
# Start development session
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = $PWD

# Run tests before development
.\run_tests.ps1 --unit

# Start backend in development mode
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Testing Workflow
```powershell
# Run all tests
.\run_tests.ps1

# Run specific test categories
.\run_tests.ps1 --api --verbose
.\run_tests.ps1 --performance

# Generate coverage report
.\run_tests.ps1 --coverage
```

### 3. Code Quality
```powershell
# Format code
black backend/

# Lint code
flake8 backend/

# Type checking
mypy backend/
```

## Production Deployment

### 1. Environment Setup
```powershell
# Create production environment
python -m venv .venv-prod
.\.venv-prod\Scripts\Activate.ps1

# Install production dependencies
pip install -r requirements.txt

# Set production environment variables
$env:ENVIRONMENT = "production"
$env:DEBUG = "false"
```

### 2. Windows Service (Optional)
Use tools like NSSM to run as Windows service:
```powershell
# Download NSSM from https://nssm.cc/
# Install as service
nssm install GazeTrackBackend
# Configure executable and arguments
```

### 3. IIS Integration (Advanced)
For IIS integration with FastAPI:
1. Install IIS with CGI support
2. Configure FastAPI with ASGI
3. Use wfastcgi or similar adapter

## Support and Resources

### Documentation
- **API Documentation**: http://127.0.0.1:8000/docs (when running)
- **Testing Guide**: See `TESTING.md`
- **Main README**: See `README.md`

### Getting Help
1. Check this troubleshooting guide
2. Review error messages carefully
3. Check system requirements
4. Verify all prerequisites are installed
5. Create an issue with detailed information

### Performance Monitoring
```powershell
# Monitor system resources
Get-Process python | Select-Object CPU, WorkingSet

# Monitor network connections
netstat -an | findstr :8000

# Monitor disk usage
Get-WmiObject -Class Win32_LogicalDisk | Select-Object DeviceID, Size, FreeSpace
```

## Next Steps

After successful setup:
1. ✅ Run tests to verify functionality
2. ✅ Explore API documentation at http://127.0.0.1:8000/docs
3. ✅ Test WebSocket connections
4. ✅ Try word suggestion endpoints
5. ✅ Experiment with gaze tracking (if hardware available)
6. ✅ Review performance metrics
7. ✅ Consider production deployment options
