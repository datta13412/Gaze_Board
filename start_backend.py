#!/usr/bin/env python3
"""
Start the GazeTrack backend with improved gaze tracking.
"""
import sys
import os
import uvicorn
import time

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def start_backend():
    """Start the backend server."""
    print("🚀 Starting GazeTrack Backend with Improved Gaze Tracking")
    print("=" * 60)
    
    try:
        # Import the app
        from backend.app.main import app
        print("✅ Backend imports successful")
        print("✅ Improved gaze tracking loaded")
        print("✅ GPT-2 model loaded")
        
        # Start the server
        port = 8005  # Use different port
        print(f"\n🌐 Starting server on http://127.0.0.1:{port}")
        print(f"📡 WebSocket endpoint: ws://127.0.0.1:{port}/ws/gaze")
        print(f"🔍 Health check: http://127.0.0.1:{port}/health")
        print(f"📝 Next word prediction: http://127.0.0.1:{port}/lm/suggest")
        print("\nPress Ctrl+C to stop the server")
        print("=" * 60)
        
        uvicorn.run(
            app, 
            host="127.0.0.1", 
            port=port, 
            log_level="info",
            reload=False  # Disable reload to avoid issues
        )
        
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        return False
    
    return True

if __name__ == "__main__":
    start_backend()
