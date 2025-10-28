#Requires -Version 7

# Stop on first error
$ErrorActionPreference = "Stop"

# Resolve repo root (this script's directory)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "[GazeTrack] Test Runner for Windows" -ForegroundColor Green
Write-Host "[GazeTrack] Using PowerShell at $PSVersionTable.PSVersion" -ForegroundColor Cyan

# Check if virtual environment exists
$venvPath = Join-Path $ScriptDir ".venv"
if (-not (Test-Path $venvPath)) {
    Write-Host "[GazeTrack] Virtual environment not found. Please run run_windows.ps1 first." -ForegroundColor Red
    exit 1
}

# Activate virtual environment
$activate = Join-Path $venvPath "Scripts\Activate.ps1"
if (Test-Path $activate) {
    . $activate
    Write-Host "[GazeTrack] Virtual environment activated" -ForegroundColor Green
} else {
    Write-Host "[GazeTrack] Could not activate virtual environment" -ForegroundColor Red
    exit 1
}

# Check if pytest is installed
try {
    python -c "import pytest; print(f'pytest version: {pytest.__version__}')" 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw "pytest not found"
    }
    Write-Host "[GazeTrack] pytest is available" -ForegroundColor Green
} catch {
    Write-Host "[GazeTrack] Installing pytest and test dependencies..." -ForegroundColor Yellow
    pip install pytest pytest-asyncio pytest-cov httpx
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[GazeTrack] Failed to install test dependencies" -ForegroundColor Red
        exit 1
    }
}

# Set environment variables for testing
$env:PYTHONPATH = $ScriptDir
$env:PYTHONUNBUFFERED = "1"
$env:TESTING = "true"

# Parse command line arguments
$testType = "all"
$verbose = $false
$coverage = $false
$parallel = $false

for ($i = 0; $i -lt $args.Length; $i++) {
    switch ($args[$i]) {
        "--api" { $testType = "api" }
        "--websocket" { $testType = "websocket" }
        "--performance" { $testType = "performance" }
        "--unit" { $testType = "unit" }
        "--verbose" { $verbose = $true }
        "--coverage" { $coverage = $true }
        "--parallel" { $parallel = $true }
        "--help" { 
            Write-Host "[GazeTrack] Usage: .\run_tests.ps1 [options]" -ForegroundColor Cyan
            Write-Host "[GazeTrack] Options:" -ForegroundColor Cyan
            Write-Host "[GazeTrack]   --api           Run API endpoint tests only" -ForegroundColor Gray
            Write-Host "[GazeTrack]   --websocket     Run WebSocket tests only" -ForegroundColor Gray
            Write-Host "[GazeTrack]   --performance   Run performance tests only" -ForegroundColor Gray
            Write-Host "[GazeTrack]   --unit          Run unit tests only" -ForegroundColor Gray
            Write-Host "[GazeTrack]   --verbose       Run tests with verbose output" -ForegroundColor Gray
            Write-Host "[GazeTrack]   --coverage      Generate test coverage report" -ForegroundColor Gray
            Write-Host "[GazeTrack]   --parallel      Run tests in parallel" -ForegroundColor Gray
            Write-Host "[GazeTrack]   --help          Show this help message" -ForegroundColor Gray
            exit 0
        }
        default {
            Write-Host "[GazeTrack] Unknown option: $($args[$i])" -ForegroundColor Yellow
            Write-Host "[GazeTrack] Use --help for usage information" -ForegroundColor Yellow
            exit 1
        }
    }
}

# Build pytest command
$pytestCmd = "pytest"

# Add test directory
if (Test-Path "tests") {
    $pytestCmd += " tests/"
} else {
    Write-Host "[GazeTrack] Tests directory not found. Creating basic test structure..." -ForegroundColor Yellow
    # Create basic test structure if it doesn't exist
    New-Item -ItemType Directory -Path "tests" -Force | Out-Null
    Write-Host "[GazeTrack] Please run this script again after creating test files." -ForegroundColor Yellow
    exit 1
}

# Add specific test selection based on test type
switch ($testType) {
    "api" { $pytestCmd += "::test_api_endpoints" }
    "websocket" { $pytestCmd += "::test_websocket" }
    "performance" { $pytestCmd += "::test_performance" }
    "unit" { $pytestCmd += " -k 'not test_performance and not test_websocket'" }
}

# Add verbosity
if ($verbose) {
    $pytestCmd += " -v"
}

# Add coverage reporting
if ($coverage) {
    $pytestCmd += " --cov=backend.app --cov-report=html --cov-report=term-missing"
}

# Add parallel execution
if ($parallel) {
    try {
        python -c "import pytest_xdist; print('pytest-xdist available')" 2>$null
        if ($LASTEXITCODE -eq 0) {
            $pytestCmd += " -n auto"
        } else {
            Write-Host "[GazeTrack] pytest-xdist not available, installing..." -ForegroundColor Yellow
            pip install pytest-xdist
            $pytestCmd += " -n auto"
        }
    } catch {
        Write-Host "[GazeTrack] Could not enable parallel execution" -ForegroundColor Yellow
    }
}

# Add additional pytest options for better Windows compatibility
$pytestCmd += " --tb=short --strict-markers --disable-warnings"

Write-Host "[GazeTrack] Running tests: $testType" -ForegroundColor Cyan
Write-Host "[GazeTrack] Command: $pytestCmd" -ForegroundColor Gray

# Run the tests
$startTime = Get-Date
try {
    Invoke-Expression $pytestCmd
    $testResult = $LASTEXITCODE
} catch {
    Write-Host "[GazeTrack] Error running tests: $_" -ForegroundColor Red
    $testResult = 1
}
$endTime = Get-Date
$duration = $endTime - $startTime

Write-Host "[GazeTrack] Test execution completed in $($duration.TotalSeconds.ToString('F2')) seconds" -ForegroundColor Cyan

# Display results
if ($testResult -eq 0) {
    Write-Host "[GazeTrack] All tests passed! ✅" -ForegroundColor Green
} else {
    Write-Host "[GazeTrack] Some tests failed! ❌" -ForegroundColor Red
}

# Display coverage report location if coverage was enabled
if ($coverage -and (Test-Path "htmlcov/index.html")) {
    $coveragePath = Resolve-Path "htmlcov/index.html"
    Write-Host "[GazeTrack] Coverage report generated: $coveragePath" -ForegroundColor Cyan
    Write-Host "[GazeTrack] Open in browser: file:///$($coveragePath.Path.Replace('\', '/'))" -ForegroundColor Cyan
}

# Provide summary and next steps
Write-Host "[GazeTrack] Test Summary:" -ForegroundColor Cyan
Write-Host "[GazeTrack] - Test Type: $testType" -ForegroundColor Gray
Write-Host "[GazeTrack] - Duration: $($duration.TotalSeconds.ToString('F2')) seconds" -ForegroundColor Gray
Write-Host "[GazeTrack] - Result: $(if ($testResult -eq 0) { 'PASSED' } else { 'FAILED' })" -ForegroundColor Gray

if ($testResult -ne 0) {
    Write-Host "[GazeTrack] Next steps:" -ForegroundColor Yellow
    Write-Host "[GazeTrack] - Check test output above for specific failures" -ForegroundColor Gray
    Write-Host "[GazeTrack] - Run with --verbose for detailed output" -ForegroundColor Gray
    Write-Host "[GazeTrack] - Run specific test types with --api, --websocket, or --performance" -ForegroundColor Gray
} else {
    Write-Host "[GazeTrack] All tests passed! Your backend is ready for deployment." -ForegroundColor Green
}

exit $testResult
