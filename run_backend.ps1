# GazeTrack Backend Startup Script
Write-Host "🚀 Starting GazeTrack Backend with Improved Gaze Tracking" -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan

# Activate conda environment
conda activate gazetrack

# Start the backend
python start_backend.py

Write-Host "`n🛑 Backend stopped" -ForegroundColor Red
Read-Host "Press Enter to exit"
