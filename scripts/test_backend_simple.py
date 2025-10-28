#!/usr/bin/env python3
"""
Simple test to start backend and keep it running.
"""
import sys
import os
import threading
import time

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def start_server():
    """Start the server in a separate thread."""
    try:
        import uvicorn
        from backend.app.main import app
        
        print("🚀 Starting backend server...")
        print("✅ Improved gaze tracking loaded")
        print("✅ GPT-2 model loaded")
        print("🌐 Server starting on http://127.0.0.1:8007")
        
        uvicorn.run(
            app, 
            host="127.0.0.1", 
            port=8007, 
            log_level="info"
        )
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("Starting GazeTrack Backend...")
    start_server()
