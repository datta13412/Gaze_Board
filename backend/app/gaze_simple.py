"""
Real gaze tracking module adapted from example.py.
"""
import cv2
import numpy as np
from typing import Dict, Optional
try:
    # Imported only for debug counters; guarded to avoid circular import during tooling
    from .main import debug_counters  # type: ignore
except Exception:
    debug_counters = None  # type: ignore
import time

# Prefer ImprovedGazeTracker if available; also detect if MediaPipe is importable for runtime switch
GAZE_TRACKING_AVAILABLE = False
GAZE_TRACKING_TYPE = "opencv"
HAVE_IMPROVED = False
HAVE_MEDIAPIPE = False
try:
    from .gaze_improved import ImprovedGazeTracker
    HAVE_IMPROVED = True
    GAZE_TRACKING_AVAILABLE = True
    GAZE_TRACKING_TYPE = "improved"
    print("Improved gaze tracking library loaded")
except ImportError:
    pass

try:
    # Optional import; used when switching at runtime
    from .gaze_mediapipe import MediaPipeGazeTracking
    HAVE_MEDIAPIPE = True
    if not HAVE_IMPROVED:
        GAZE_TRACKING_AVAILABLE = True
        GAZE_TRACKING_TYPE = "mediapipe"
        print("MediaPipe gaze tracking library loaded")
except ImportError:
    if not HAVE_IMPROVED:
        GAZE_TRACKING_AVAILABLE = False
        GAZE_TRACKING_TYPE = "opencv"
        print("MediaPipe gaze tracking library not available, using OpenCV fallback")

class GazeProcessor:
    """Real gaze processor using gaze_tracking library."""
    
    def __init__(self):
        self.last_frame_time = 0
        self.frame_count = 0
        self.fps = 0
        self.active_tracker = GAZE_TRACKING_TYPE  # "improved" | "mediapipe" | "opencv"
        self.consecutive_tracking_false = 0
        # Direction smoothing state
        self.ema_dx = 0.0
        self.ema_dy = 0.0
        self.bias_dx = 0.0
        self.bias_dy = 0.0
        self.neutral_warmup_count = 0
        self.dir_prev = "CENTER"
        self.dir_stable = "CENTER"
        self.dir_stable_ms = 0.0
        self.last_proc_ts = time.time()
        # Blink smoothing
        self.ear_ema = 1.0
        self.last_blink_ts = 0.0
        self.blink_state = False
        # Initialize cascades for fallback regardless of tracker type
        try:
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
        except Exception:
            self.face_cascade = None
            self.eye_cascade = None

        if GAZE_TRACKING_AVAILABLE and GAZE_TRACKING_TYPE == "improved" and HAVE_IMPROVED:
            self.gaze = ImprovedGazeTracker()
            print("Improved gaze tracking initialized")
        elif GAZE_TRACKING_AVAILABLE and GAZE_TRACKING_TYPE == "mediapipe" and HAVE_MEDIAPIPE:
            self.gaze = MediaPipeGazeTracking()
            self.active_tracker = "mediapipe"
            print("MediaPipe gaze tracking initialized")
        else:
            self.gaze = None
            # Initialize OpenCV face detection for fallback
            print("OpenCV fallback initialized")
            print("Using fallback gaze tracking")
    
    def process_frame(self, frame_bytes: bytes) -> Dict:
        """
        Process a JPEG frame and return real gaze information.
        
        Args:
            frame_bytes: JPEG encoded frame bytes
            
        Returns:
            Dict with gaze information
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
            
            if GAZE_TRACKING_AVAILABLE and self.gaze:
                # Use real gaze tracking
                result = None
                if self.active_tracker == "improved":
                    # Use improved gaze tracker
                    # Some implementations expect RGB; convert for robustness
                    try:
                        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    except Exception:
                        rgb = frame
                    gaze_x, gaze_y, tracking, left_iris, right_iris, is_blinking, ear = self.gaze.get_gaze_position(rgb)

                    if not tracking:
                        # Count failures; do not switch away from improved unless explicitly enabled
                        self.consecutive_tracking_false += 1
                        # Attempt an uncalibrated iris-based mapping using the same face mesh
                        try:
                            results = self.gaze.face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                            if results and getattr(results, 'multi_face_landmarks', None):
                                lm = results.multi_face_landmarks[0]
                                left_iris = self.gaze._get_iris_center_improved(lm, self.gaze.LEFT_IRIS_INDICES)
                                right_iris = self.gaze._get_iris_center_improved(lm, self.gaze.RIGHT_IRIS_INDICES)
                                if left_iris is not None and right_iris is not None:
                                    avg_x = float((float(left_iris[0]) + float(right_iris[0])) / 2.0)
                                    avg_y = float((float(left_iris[1]) + float(right_iris[1])) / 2.0)
                                    avg_x = float(max(0.0, min(1.0, avg_x)))
                                    avg_y = float(max(0.0, min(1.0, avg_y)))
                                    h, w = frame.shape[:2]
                                    result = {
                                        "x": avg_x,
                                        "y": avg_y,
                                        "blink": False,
                                        "left": bool(avg_x < 0.4),
                                        "right": bool(avg_x > 0.6),
                                        "center": bool(0.4 <= avg_x <= 0.6),
                                        "confidence": 0.6,
                                        "fps": self.fps,
                                        "frame_count": self.frame_count,
                                        "timestamp": current_time,
                                        "ear": float(1.0),
                                        "tracking": True,
                                        "frame_size": {"width": int(w), "height": int(h)},
                                        "tracker": "improved_raw",
                                    }
                                else:
                                    result = None
                            else:
                                result = None
                        except Exception:
                            result = None
                    else:
                        # clamp x,y into [0,1]
                        gaze_x = float(max(0.0, min(1.0, float(gaze_x))))
                        gaze_y = float(max(0.0, min(1.0, float(gaze_y))))
                        h, w = frame.shape[:2]
                        result = {
                            "x": gaze_x,
                            "y": gaze_y,
                            "blink": bool(is_blinking),
                            "left": bool(gaze_x < 0.4),
                            "right": bool(gaze_x > 0.6),
                            "center": bool(0.4 <= gaze_x <= 0.6),
                            "confidence": self._calculate_confidence(),
                            "fps": self.fps,
                            "frame_count": self.frame_count,
                            "timestamp": current_time,
                            "ear": float(ear) if isinstance(ear, (int, float)) else 1.0,
                            "tracking": True,
                            "frame_size": {"width": int(w), "height": int(h)},
                            "tracker": "improved",
                        }
                        # Add pupil coordinates if available (ImprovedGazeTracker interface)
                        if left_iris is not None:
                            result["left_pupil"] = self.gaze._norm_to_pixel(left_iris)
                        if right_iris is not None:
                            result["right_pupil"] = self.gaze._norm_to_pixel(right_iris)
                        # Try to compute eye-relative offsets (iris vs eye box) for robust direction
                        try:
                            fm = self.gaze.face_mesh.process(rgb)
                            if fm and getattr(fm, 'multi_face_landmarks', None):
                                lms = fm.multi_face_landmarks[0].landmark
                                def eye_center_wh(indices):
                                    xs = [lms[i].x for i in indices if i < len(lms)]
                                    ys = [lms[i].y for i in indices if i < len(lms)]
                                    if not xs or not ys:
                                        return 0.5, 0.5, 1e-6, 1e-6
                                    cx = float(sum(xs) / len(xs))
                                    cy = float(sum(ys) / len(ys))
                                    w = float(max(xs) - min(xs))
                                    h = float(max(ys) - min(ys))
                                    return cx, cy, max(w, 1e-6), max(h, 1e-6)
                                lc_x, lc_y, lw, lh = eye_center_wh(self.gaze.LEFT_EYE_INDICES)
                                rc_x, rc_y, rw, rh = eye_center_wh(self.gaze.RIGHT_EYE_INDICES)
                                if left_iris is not None and right_iris is not None:
                                    rel_lx = (float(left_iris[0]) - lc_x) / lw
                                    rel_ly = (float(left_iris[1]) - lc_y) / lh
                                    rel_rx = (float(right_iris[0]) - rc_x) / rw
                                    rel_ry = (float(right_iris[1]) - rc_y) / rh
                                    ndx0 = (rel_lx + rel_rx) / 2.0
                                    ndy0 = (rel_ly + rel_ry) / 2.0
                                    # Store for debugging
                                    result["ndx0"] = ndx0
                                    result["ndy0"] = ndy0
                                    # Override raw deltas by eye-relative values
                                    result["_dir_source"] = "iris_rel"
                                    result["_dx_raw"] = ndx0
                                    result["_dy_raw"] = ndy0
                        except Exception:
                            pass
                # No MediaPipe branch to honor "improved only" preference
                # If still no result and we have neither tracker producing a value, only then fallback to OpenCV
                if result is None:
                    result = self._opencv_fallback(frame, current_time)
                # Add direction classification with smoothing/auto-neutral and robust blink
                try:
                    # Prefer eye-relative raw deltas if computed
                    if "_dx_raw" in result and "_dy_raw" in result:
                        dx_raw = float(result.get("_dx_raw", 0.0))
                        dy_raw = float(result.get("_dy_raw", 0.0))
                    else:
                        dx_raw = float(result.get("x", 0.5)) - 0.5
                        dy_raw = float(result.get("y", 0.5)) - 0.5
                    # median filter via small EMA + bias
                    a = 0.25
                    self.ema_dx = (1 - a) * self.ema_dx + a * dx_raw
                    self.ema_dy = (1 - a) * self.ema_dy + a * dy_raw
                    # Warm-up auto-neutral
                    if self.neutral_warmup_count < 30:
                        self.bias_dx = (self.bias_dx * self.neutral_warmup_count + self.ema_dx) / (self.neutral_warmup_count + 1)
                        self.bias_dy = (self.bias_dy * self.neutral_warmup_count + self.ema_dy) / (self.neutral_warmup_count + 1)
                        self.neutral_warmup_count += 1
                    ndx = self.ema_dx - self.bias_dx
                    ndy = self.ema_dy - self.bias_dy
                    # Hysteresis thresholds
                    enterX = 0.08; enterY = 0.08
                    exitX = 0.05; exitY = 0.05
                    cur_dir = "CENTER"
                    # Prefer vertical when eyes move up/down (common for eyelid occlusion causing x jitter)
                    scaleY = 1.8
                    wx = abs(ndx)
                    wy = abs(ndy) * scaleY
                    if abs(ndx) <= exitX and abs(ndy) <= exitY:
                        cur_dir = "CENTER"
                    elif wx >= wy:
                        cur_dir = "RIGHT" if ndx > 0 else "LEFT"
                    else:
                        cur_dir = "DOWN" if ndy > 0 else "UP"
                    now = time.time()
                    dt_ms = (now - self.last_proc_ts) * 1000.0
                    self.last_proc_ts = now
                    if cur_dir == self.dir_prev:
                        self.dir_stable_ms += dt_ms
                    else:
                        self.dir_stable_ms = 0
                    self.dir_prev = cur_dir
                    if self.dir_stable_ms >= 120:
                        self.dir_stable = cur_dir
                    # Slow drift correction when stably centered
                    if self.dir_stable == "CENTER" and self.dir_stable_ms >= 800:
                        self.bias_dx = 0.98 * self.bias_dx + 0.02 * self.ema_dx
                        self.bias_dy = 0.98 * self.bias_dy + 0.02 * self.ema_dy
                    result["dir"] = self.dir_stable
                    result["bias_dx"] = self.bias_dx
                    result["bias_dy"] = self.bias_dy
                    # Blink robustness using EAR baseline
                    try:
                        ear = float(result.get("ear", 1.0))
                        self.ear_ema = 0.8 * self.ear_ema + 0.2 * ear
                        blink_detected = bool(result.get("blink", False)) or (ear < min(0.23, self.ear_ema * 0.7))
                        # Debounce: min 180ms between blinks
                        if blink_detected and not self.blink_state and (now - self.last_blink_ts) * 1000.0 > 180:
                            self.blink_state = True
                            self.last_blink_ts = now
                        elif not blink_detected and self.blink_state and (now - self.last_blink_ts) * 1000.0 > 120:
                            self.blink_state = False
                            self.last_blink_ts = now
                        result["blink"] = self.blink_state
                    except Exception:
                        pass
                except Exception:
                    result["dir"] = "CENTER"
            else:
                # Fallback using OpenCV face detection
                result = self._opencv_fallback(frame, current_time)
                result["dir"] = "CENTER"
            
            return result
            
        except Exception as e:
            return {"error": f"Gaze processing failed: {str(e)}"}
    
    def _opencv_fallback(self, frame, current_time):
        """Fallback gaze tracking using OpenCV face detection."""
        height, width = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Improve contrast for detection
        try:
            gray = cv2.equalizeHist(gray)
        except Exception:
            pass
        
        # Detect faces
        faces = []
        if self.face_cascade is not None:
            # Slightly more sensitive parameters
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(60, 60))
        
        if len(faces) > 0:
            try:
                if debug_counters is not None:
                    debug_counters["faces_detected"] = debug_counters.get("faces_detected", 0) + 1
            except Exception:
                pass
            # Use the largest face
            face = max(faces, key=lambda x: x[2] * x[3])
            x, y, w, h = face
            
            # Detect eyes within the face
            roi_gray = gray[y:y+h, x:x+w]
            eyes = []
            if self.eye_cascade is not None:
                eyes = self.eye_cascade.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=3, minSize=(20, 20))
            
            if len(eyes) >= 2:
                try:
                    if debug_counters is not None:
                        debug_counters["eyes_pair"] = debug_counters.get("eyes_pair", 0) + 1
                except Exception:
                    pass
                # Calculate gaze based on eye positions
                eye_centers = []
                for (ex, ey, ew, eh) in eyes:
                    eye_centers.append((x + ex + ew//2, y + ey + eh//2))
                
                if len(eye_centers) >= 2:
                    # Calculate average eye position
                    avg_x = sum(center[0] for center in eye_centers) / len(eye_centers)
                    avg_y = sum(center[1] for center in eye_centers) / len(eye_centers)
                    
                    # Convert to normalized coordinates (0-1)
                    gaze_x = avg_x / width
                    gaze_y = avg_y / height
                    
                    # Determine gaze direction
                    is_left = gaze_x < 0.4
                    is_right = gaze_x > 0.6
                    is_center = 0.4 <= gaze_x <= 0.6
                    
                    confidence = 0.8  # Higher confidence when eyes are detected
                    
                    return {
                        "x": gaze_x,
                        "y": gaze_y,
                        "blink": False,  # Can't detect blinks with this method
                        "left": is_left,
                        "right": is_right,
                        "center": is_center,
                        "confidence": confidence,
                        "fps": self.fps,
                        "frame_count": self.frame_count,
                        "timestamp": current_time,
                        "frame_size": {"width": width, "height": height},
                        "fallback": True,
                        "method": "opencv_face_detection"
                    }
        
        # If no face/eyes detected, return center position with low confidence
        return {
            "x": 0.5,
            "y": 0.5,
            "blink": False,
            "left": False,
            "right": False,
            "center": True,
            "confidence": 0.2,  # Low confidence when no face detected
            "fps": self.fps,
            "frame_count": self.frame_count,
            "timestamp": current_time,
            "frame_size": {"width": width, "height": height},
            "fallback": True,
            "method": "opencv_no_face"
        }

    def _calculate_confidence(self) -> float:
        """Calculate confidence score based on available features."""
        if not GAZE_TRACKING_AVAILABLE or not self.gaze:
            return 0.5
        
        confidence = 0.0
        
        # Some trackers (ImprovedGazeTracker) don't expose pupil_* or is_* helpers.
        # Use feature-gated checks and a sane fallback baseline.
        try:
            if hasattr(self.gaze, 'pupil_left_coords') and hasattr(self.gaze, 'pupil_right_coords'):
                left_pupil = self.gaze.pupil_left_coords()
                right_pupil = self.gaze.pupil_right_coords()
                if left_pupil and right_pupil:
                    confidence += 0.5
        except Exception:
            pass

        try:
            has_is_left = hasattr(self.gaze, 'is_left') and callable(getattr(self.gaze, 'is_left'))
            has_is_right = hasattr(self.gaze, 'is_right') and callable(getattr(self.gaze, 'is_right'))
            has_is_center = hasattr(self.gaze, 'is_center') and callable(getattr(self.gaze, 'is_center'))
            if has_is_left and has_is_right and has_is_center:
                if self.gaze.is_left() or self.gaze.is_right() or self.gaze.is_center():
                    confidence += 0.3
        except Exception:
            pass
        
        try:
            has_is_blinking = hasattr(self.gaze, 'is_blinking') and callable(getattr(self.gaze, 'is_blinking'))
            if has_is_blinking and not self.gaze.is_blinking():
                confidence += 0.2
        except Exception:
            pass

        # Ensure a reasonable baseline when tracker lacks helper APIs
        if confidence == 0.0:
            confidence = 0.7
            
        return min(confidence, 1.0)
    
    def reset(self):
        """Reset the gaze processor state."""
        if GAZE_TRACKING_AVAILABLE and GAZE_TRACKING_TYPE == "improved" and self.gaze:
            self.gaze = ImprovedGazeTracker()
        elif GAZE_TRACKING_AVAILABLE and GAZE_TRACKING_TYPE == "mediapipe" and self.gaze:
            self.gaze = MediaPipeGazeTracking()
        self.last_frame_time = 0
        self.frame_count = 0
        self.fps = 0

# Global gaze processor instance
gaze_processor = GazeProcessor()
