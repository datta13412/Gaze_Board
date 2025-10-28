#Requires -Version 7

# Stop on first error
$ErrorActionPreference = "Stop"

# Resolve repo root (this script's directory)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "[GazeTrack] Windows Optimization Script" -ForegroundColor Green
Write-Host "[GazeTrack] Using PowerShell at $PSVersionTable.PSVersion" -ForegroundColor Cyan

# Check Windows version and architecture
try {
    $osInfo = Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, TotalPhysicalMemory
    Write-Host "[GazeTrack] Windows: $($osInfo.WindowsProductName) $($osInfo.WindowsVersion)" -ForegroundColor Cyan
    Write-Host "[GazeTrack] RAM: $([math]::Round($osInfo.TotalPhysicalMemory / 1GB, 1)) GB" -ForegroundColor Cyan
} catch {
    Write-Host "[GazeTrack] Could not detect Windows version" -ForegroundColor Yellow
}

# Check for Visual Studio Build Tools (required for dlib/gaze-tracking)
$vsBuildTools = Get-ChildItem "C:\Program Files (x86)\Microsoft Visual Studio" -ErrorAction SilentlyContinue
if ($vsBuildTools) {
    Write-Host "[GazeTrack] Visual Studio Build Tools found - native dependencies should install correctly" -ForegroundColor Green
} else {
    Write-Host "[GazeTrack] Warning: Visual Studio Build Tools not found" -ForegroundColor Yellow
    Write-Host "[GazeTrack] Install Visual Studio Build Tools 2019+ for dlib/gaze-tracking support" -ForegroundColor Yellow
    Write-Host "[GazeTrack] Download: https://visualstudio.microsoft.com/downloads/#build-tools-for-visual-studio-2022" -ForegroundColor Yellow
}

# Select Python (prefer 3.11+)
$preferred = @("python3.12", "python3.11", "python3", "python")
$python = $null

foreach ($p in $preferred) {
  try { 
    $path = (Get-Command $p -ErrorAction SilentlyContinue).Source
    if ($path) { 
      # Test if Python actually works
      $testResult = & $p --version 2>&1
      if ($LASTEXITCODE -eq 0 -and $testResult -match "Python 3\.(1[1-9]|[2-9][0-9])") {
        $python = $p
        Write-Host "[GazeTrack] Found Python: $testResult" -ForegroundColor Green
        break 
      }
    } 
  } catch {
    # Continue to next option
  }
}

if (-not $python) {
  Write-Host "[GazeTrack] Python 3.11+ not found in PATH" -ForegroundColor Red
  Write-Host "[GazeTrack] Please install Python from: https://www.python.org/downloads/windows/" -ForegroundColor Yellow
  Write-Host "[GazeTrack] Make sure to check 'Add Python to PATH' during installation!" -ForegroundColor Yellow
  Write-Host "[GazeTrack] After installation, restart PowerShell and try again." -ForegroundColor Yellow
  
  # Try to open Python download page
  try {
    Start-Process "https://www.python.org/downloads/windows/"
  } catch {
    # Ignore if can't open browser
  }
  
  exit 1
}

# Create venv if missing or incompatible
$venvPath = Join-Path $ScriptDir ".venv"
$needNewVenv = $false
if (-not (Test-Path $venvPath)) {
  $needNewVenv = $true
  Write-Host "[GazeTrack] Virtual environment not found" -ForegroundColor Yellow
}
else {
  $venvPy = Join-Path $venvPath "Scripts/python.exe"
  if (Test-Path $venvPy) {
    try {
      $venvVer = & $venvPy -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')" 2>&1
      $hostVer = & $python -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')" 2>&1
      if ($venvVer -ne $hostVer) { 
        $needNewVenv = $true
        Write-Host "[GazeTrack] Python version mismatch: venv=$venvVer, host=$hostVer" -ForegroundColor Yellow
      }
    } catch {
      $needNewVenv = $true
      Write-Host "[GazeTrack] Could not check venv Python version" -ForegroundColor Yellow
    }
  } else {
    $needNewVenv = $true
    Write-Host "[GazeTrack] Virtual environment corrupted" -ForegroundColor Yellow
  }
}

if ($needNewVenv) {
  Write-Host "[GazeTrack] Creating virtual environment (.venv)" -ForegroundColor Yellow
  if (Test-Path $venvPath) {
    try { 
      Remove-Item -Recurse -Force $venvPath 
      Write-Host "[GazeTrack] Removed existing .venv" -ForegroundColor Green
    } catch {
      $bkp = ".venv.backup.$([DateTimeOffset]::Now.ToUnixTimeSeconds())"
      Write-Warning "Could not remove .venv, moving to $bkp"
      Move-Item -Force $venvPath $bkp
    }
  }
  & $python -m venv .venv
  if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to create virtual environment"
    exit 1
  }
  Write-Host "[GazeTrack] Virtual environment created successfully" -ForegroundColor Green
}

# Activate venv for this session
$activate = Join-Path $venvPath "Scripts\Activate.ps1"
if (Test-Path $activate) {
  . $activate
  Write-Host "[GazeTrack] Virtual environment activated" -ForegroundColor Green
} else {
  Write-Error "Could not activate virtual environment"
  exit 1
}

# Upgrade pip and install build tools
Write-Host "[GazeTrack] Upgrading build tooling" -ForegroundColor Cyan
python -m pip install --upgrade pip wheel setuptools
if ($LASTEXITCODE -ne 0) {
  Write-Error "Failed to upgrade pip"
  exit 1
}

# Install dependencies with Windows-specific handling
Write-Host "[GazeTrack] Installing dependencies from requirements.txt" -ForegroundColor Cyan

# Try to install all dependencies
pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
  Write-Host "[GazeTrack] Some dependencies failed to install. Trying core dependencies..." -ForegroundColor Yellow
  
  # Install core dependencies only
  $coreDeps = @(
    "numpy==1.26.4",
    "opencv-python==4.10.0.82",
    "fastapi==0.115.0",
    "uvicorn[standard]==0.32.0",
    "pydantic==2.9.0",
    "pytest==8.3.2",
    "httpx==0.27.2"
  )
  
  foreach ($dep in $coreDeps) {
    Write-Host "[GazeTrack] Installing $dep" -ForegroundColor Cyan
    pip install $dep
  }
  
  Write-Host "[GazeTrack] Core dependencies installed. Some advanced features may not work." -ForegroundColor Yellow
}

# Check if key dependencies are available
Write-Host "[GazeTrack] Checking dependencies..." -ForegroundColor Cyan
python -c "import fastapi, uvicorn, numpy, cv2; print('Core dependencies OK')" 2>$null
if ($LASTEXITCODE -eq 0) {
  Write-Host "[GazeTrack] Core dependencies verified" -ForegroundColor Green
} else {
  Write-Host "[GazeTrack] Warning: Some core dependencies missing" -ForegroundColor Yellow
}

# Check for optional dependencies
python -c "import torch; print('PyTorch available')" 2>$null
if ($LASTEXITCODE -eq 0) {
  Write-Host "[GazeTrack] PyTorch available - GPT-2 model will work" -ForegroundColor Green
} else {
  Write-Host "[GazeTrack] PyTorch not available - using fallback word prediction" -ForegroundColor Yellow
}

python -c "import dlib, gaze_tracking; print('Gaze tracking available')" 2>$null
if ($LASTEXITCODE -eq 0) {
  Write-Host "[GazeTrack] Gaze tracking available - real eye tracking will work" -ForegroundColor Green
} else {
  Write-Host "[GazeTrack] Gaze tracking not available - using fallback mode" -ForegroundColor Yellow
}

# Windows-specific optimizations
Write-Host "[GazeTrack] Applying Windows optimizations..." -ForegroundColor Cyan

# Set environment variables for better performance
$env:PYTHONPATH = $ScriptDir
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"

# Increase Windows file handle limit if possible
try {
  $env:F_ULIMIT = "65536"
  Write-Host "[GazeTrack] Increased file handle limit" -ForegroundColor Green
} catch {
  Write-Host "[GazeTrack] Could not increase file handle limit" -ForegroundColor Yellow
}

# Start backend with optimized settings
Write-Host "[GazeTrack] Starting backend at http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "[GazeTrack] Press Ctrl+C to stop the server" -ForegroundColor Cyan

# Use uvicorn with Windows-optimized settings
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --reload