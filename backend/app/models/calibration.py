"""
Calibration model for storing and retrieving gaze calibration matrices.
"""
from typing import Dict, Optional, Tuple
import json
import os
import time
from pathlib import Path

class CalibrationStore:
    """In-memory calibration storage with optional persistence."""
    
    def __init__(self, persist_path: Optional[str] = None):
        self.calibrations: Dict[str, Dict] = {}
        self.persist_path = persist_path
        if persist_path and os.path.exists(persist_path):
            self._load_from_file()
    
    def _load_from_file(self):
        """Load calibrations from JSON file."""
        try:
            with open(self.persist_path, 'r') as f:
                self.calibrations = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            self.calibrations = {}
    
    def _save_to_file(self):
        """Save calibrations to JSON file."""
        if self.persist_path:
            os.makedirs(os.path.dirname(self.persist_path), exist_ok=True)
            with open(self.persist_path, 'w') as f:
                json.dump(self.calibrations, f, indent=2)
    
    def store_calibration(self, device_id: str, orientation: str, 
                         calibration_matrix: list, screen_bounds: Tuple[int, int, int, int]):
        """Store calibration matrix for a device and orientation."""
        key = f"{device_id}_{orientation}"
        self.calibrations[key] = {
            "matrix": calibration_matrix,
            "screen_bounds": screen_bounds,
            "timestamp": str(time.time())
        }
        self._save_to_file()
    
    def get_calibration(self, device_id: str, orientation: str) -> Optional[Dict]:
        """Get calibration matrix for a device and orientation."""
        key = f"{device_id}_{orientation}"
        return self.calibrations.get(key)
    
    def list_calibrations(self) -> Dict[str, Dict]:
        """List all stored calibrations."""
        return self.calibrations.copy()

# Global calibration store instance
calibration_store = CalibrationStore("backend/data/calibrations.json")
