"""
Gaze tracking module adapted from example.py for backend processing.
"""
import cv2
import numpy as np
from typing import Dict, Optional, Tuple
import time
from gaze_tracking import GazeTracking

class GazeProcessor:
    """Processes video frames to extract gaze information."""
    
    def __init__(self):
        self.gaze = GazeTracking()
        self.last_frame_time = 0
        self.frame_count = 0
        self.fps = 0
    
    def process_frame(self, frame_bytes: bytes) -> Dict:
        """
        Process a JPEG frame and return gaze information.
        
        Args:
            frame_bytes: JPEG encoded frame bytes
            
        Returns:
            Dict with gaze information: x, y, blink, left, right, center, confidence
        """
        try:
            # Decode JPEG frame
            nparr = np.frombuffer(frame_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return {"error": "Failed to decode frame"}
            
            # Update FPS calculation
            current_time = time.time()
            if self.last_frame_time > 0:
                self.fps = 1.0 / (current_time - self.last_frame_time)
            self.last_frame_time = current_time
            self.frame_count += 1
            
            # Process with gaze tracking
            self.gaze.refresh(frame)
            
            # Extract gaze information
            result = {
                "x": self.gaze.horizontal_ratio(),
                "y": self.gaze.vertical_ratio(),
                "blink": self.gaze.is_blinking(),
                "left": self.gaze.is_left(),
                "right": self.gaze.is_right(),
                "center": self.gaze.is_center(),
                "confidence": self._calculate_confidence(),
                "fps": self.fps,
                "frame_count": self.frame_count,
                "timestamp": current_time
            }
            
            # Add pupil coordinates if available
            left_pupil = self.gaze.pupil_left_coords()
            right_pupil = self.gaze.pupil_right_coords()
            
            if left_pupil:
                result["left_pupil"] = left_pupil
            if right_pupil:
                result["right_pupil"] = right_pupil
                
            return result
            
        except Exception as e:
            return {"error": f"Gaze processing failed: {str(e)}"}
    
    def _calculate_confidence(self) -> float:
        """Calculate confidence score based on available features."""
        confidence = 0.0
        
        # Check if pupils are detected
        left_pupil = self.gaze.pupil_left_coords()
        right_pupil = self.gaze.pupil_right_coords()
        
        if left_pupil and right_pupil:
            confidence += 0.5
        
        # Check if we have a valid gaze direction
        if self.gaze.is_left() or self.gaze.is_right() or self.gaze.is_center():
            confidence += 0.3
        
        # Check if not blinking (more reliable when eyes are open)
        if not self.gaze.is_blinking():
            confidence += 0.2
            
        return min(confidence, 1.0)
    
    def reset(self):
        """Reset the gaze tracker state."""
        self.gaze = GazeTracking()
        self.last_frame_time = 0
        self.frame_count = 0
        self.fps = 0

# Global gaze processor instance
gaze_processor = GazeProcessor()
