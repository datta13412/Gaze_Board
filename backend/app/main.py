"""
FastAPI backend for eye-typing system.
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import json
import time
import asyncio
import base64
from io import BytesIO
import tempfile

from .gaze_simple import gaze_processor
from .lm_simple import next_word_predictor
from .models.calibration import calibration_store

app = FastAPI(title="Eye Typing Backend", version="1.0.0")

# Add CORS middleware for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class SuggestRequest(BaseModel):
    context: str
    k: int = 5

class SuggestResponse(BaseModel):
    suggestions: List[str]
    inference_time_ms: float

class CalibrationRequest(BaseModel):
    device_id: str
    orientation: str
    calibration_matrix: List[List[float]]
    screen_bounds: List[int]  # [x, y, width, height]

class HealthResponse(BaseModel):
    status: str
    timestamp: float
    gaze_fps: float
    model_loaded: bool

class TTSRequest(BaseModel):
    text: str
    lang: Optional[str] = "en"

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_gaze_data(self, data: dict):
        """Send gaze data to all connected clients."""
        if self.active_connections:
            message = json.dumps(data)
            # Send to all connections (in production, you might want to target specific clients)
            for connection in self.active_connections:
                try:
                    await connection.send_text(message)
                except:
                    # Remove dead connections
                    self.disconnect(connection)

manager = ConnectionManager()

# Simple in-memory debug counters
debug_counters = {
    "frames_in": 0,
    "gaze_out": 0,
    "errors": 0,
    "tracking_true": 0,
    "fallback": 0,
    "opencv_no_face": 0,
    "faces_detected": 0,
    "eyes_pair": 0,
}

# Last preprocessed frame for debugging
last_frame_bytes: bytes | None = None
last_frame_meta: dict = {}
last_debug_state: dict = {}

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="ok",
        timestamp=time.time(),
        gaze_fps=gaze_processor.fps,
        model_loaded=next_word_predictor.model_loaded
    )

@app.get("/debug/stats")
async def debug_stats():
    """Return rolling debug counters for quick device → backend diagnostics."""
    return {
        **debug_counters,
        "gaze_fps": gaze_processor.fps,
        "frame_count": gaze_processor.frame_count,
        "timestamp": time.time(),
    }

@app.get("/debug/last_frame")
async def debug_last_frame():
    """Return the last preprocessed JPEG frame (if any)."""
    global last_frame_bytes
    if not last_frame_bytes:
        raise HTTPException(status_code=404, detail="No frame captured yet")
    return StreamingResponse(BytesIO(last_frame_bytes), media_type="image/jpeg")

@app.get("/debug/last_frame_meta")
async def debug_last_frame_meta():
    """Return metadata for the last preprocessed frame (width/height/timestamp)."""
    return last_frame_meta or {"message": "No frame captured yet"}

@app.get("/debug/dir")
async def debug_dir_state():
    """Return latest direction/blink debug state from the websocket pipeline."""
    if not last_debug_state:
        return {"message": "No debug state yet"}
    return { **last_debug_state, "timestamp": time.time() }

@app.get("/debug/last_frame_annotated")
async def debug_last_frame_annotated():
    """Return last preprocessed frame annotated with DIR and offsets."""
    global last_frame_bytes, last_debug_state
    if not last_frame_bytes:
        raise HTTPException(status_code=404, detail="No frame captured yet")
    try:
        from PIL import Image, ImageDraw
        im = Image.open(BytesIO(last_frame_bytes)).convert('RGB')
        draw = ImageDraw.Draw(im)
        w, h = im.size
        # Overlay text box
        dirv = last_debug_state.get("dir", "CENTER")
        ndx0 = last_debug_state.get("ndx0")
        ndy0 = last_debug_state.get("ndy0")
        bias_dx = last_debug_state.get("bias_dx")
        bias_dy = last_debug_state.get("bias_dy")
        ear = last_debug_state.get("ear")
        text_lines = [
            f"DIR: {dirv}",
            f"ndx0: {ndx0:.3f} ndy0: {ndy0:.3f}" if ndx0 is not None and ndy0 is not None else "ndx0/ndy0: n/a",
            f"bias: ({(bias_dx or 0):.3f},{(bias_dy or 0):.3f})",
            f"ear: {(ear or 0):.3f}",
        ]
        y = 5
        for t in text_lines:
            draw.rectangle([(4, y-2), (4 + draw.textlength(t) + 6, y+12)], fill=(0,0,0,128))
            draw.text((7, y), t, fill=(255,255,0))
            y += 16
        # Draw center and arrow for DIR
        cx, cy = w//2, h//2
        draw.ellipse([(cx-4, cy-4), (cx+4, cy+4)], outline=(255,0,0), width=2)
        arrow_len = int(min(w, h) * 0.25)
        tx, ty = cx, cy
        if dirv == "LEFT":
            tx -= arrow_len
        elif dirv == "RIGHT":
            tx += arrow_len
        elif dirv == "UP":
            ty -= arrow_len
        elif dirv == "DOWN":
            ty += arrow_len
        if dirv != "CENTER":
            draw.line([(cx, cy), (tx, ty)], fill=(0,255,255), width=4)
            # Arrow head
            draw.ellipse([(tx-5, ty-5), (tx+5, ty+5)], fill=(0,255,255))
        buf = BytesIO()
        im.save(buf, format='JPEG', quality=85)
        buf.seek(0)
        return StreamingResponse(buf, media_type="image/jpeg")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/lm/suggest", response_model=SuggestResponse)
async def suggest_next_words(request: SuggestRequest):
    """Get next word suggestions."""
    start_time = time.time()
    
    suggestions = next_word_predictor.suggest(request.context, request.k)
    inference_time = (time.time() - start_time) * 1000
    
    return SuggestResponse(
        suggestions=suggestions,
        inference_time_ms=inference_time
    )

@app.post("/calibration")
async def store_calibration(request: CalibrationRequest):
    """Store calibration matrix for a device."""
    try:
        calibration_store.store_calibration(
            device_id=request.device_id,
            orientation=request.orientation,
            calibration_matrix=request.calibration_matrix,
            screen_bounds=tuple(request.screen_bounds)
        )
        return {"status": "success", "message": "Calibration stored"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/calibration/{device_id}")
async def get_calibration(device_id: str, orientation: str = "portrait"):
    """Get calibration matrix for a device."""
    calibration = calibration_store.get_calibration(device_id, orientation)
    if calibration is None:
        raise HTTPException(status_code=404, detail="Calibration not found")
    return calibration

@app.get("/calibrations")
async def list_calibrations():
    """List all stored calibrations."""
    return calibration_store.list_calibrations()

@app.websocket("/ws/gaze")
async def websocket_gaze_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time gaze processing."""
    global last_debug_state, last_frame_bytes, last_frame_meta
    await manager.connect(websocket)
    
    try:
        while True:
            # Receive data from client (binary frames or JSON control)
            msg = await websocket.receive()
            
            try:
                # Starlette provides {'type': 'websocket.receive', 'bytes': b'...'} for binary frames
                if isinstance(msg, dict) and msg.get("bytes") is not None:
                    # Raw JPEG frame bytes via binary WS
                    frame_bytes = msg["bytes"]
                    # Optional downscale
                    try:
                        import io
                        from PIL import Image, ImageOps
                        # Only run PIL when frames are large (>30KB)
                        if len(frame_bytes) > 30000:
                            with Image.open(io.BytesIO(frame_bytes)) as im:
                                im = im.convert('RGB')
                                try:
                                    im = ImageOps.exif_transpose(im)
                                except Exception:
                                    pass
                                if im.width > im.height:
                                    im = im.rotate(90, expand=True)
                                im = ImageOps.mirror(im)
                                im.thumbnail((192, 192))
                                buf = io.BytesIO()
                                im.save(buf, format='JPEG', quality=35)
                                frame_bytes = buf.getvalue()
                                # Save debug frame and meta for GazeTest annotated preview (when PIL path used)
                                try:
                                    last_frame_bytes = frame_bytes
                                    last_frame_meta = {"width": im.width, "height": im.height, "timestamp": time.time()}
                                except Exception:
                                    pass
                    except Exception:
                        pass

                    # Always save a debug frame, even if we skipped PIL path (small frames)
                    try:
                        if not last_frame_bytes:
                            last_frame_bytes = frame_bytes
                        # If meta missing or came from non-PIL path, try to parse dimensions lazily
                        if not last_frame_meta or not last_frame_meta.get("width"):
                            try:
                                from PIL import Image
                                import io
                                with Image.open(io.BytesIO(frame_bytes)) as im2:
                                    last_frame_meta = {"width": im2.width, "height": im2.height, "timestamp": time.time()}
                            except Exception:
                                last_frame_meta = {"timestamp": time.time()}
                    except Exception:
                        pass

                    # Process gaze
                    start = time.perf_counter()
                    debug_counters["frames_in"] += 1
                    gaze_result = gaze_processor.process_frame(frame_bytes)
                    proc_ms = int((time.perf_counter() - start) * 1000)

                    if isinstance(gaze_result, dict) and gaze_result.get("error"):
                        debug_counters["errors"] += 1
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "message": gaze_result.get("error"),
                            "timestamp": time.time()
                        }))
                        fallback = {"x": 0.5, "y": 0.5, "blink": False, "tracking": False, "fps": gaze_processor.fps}
                        debug_counters["fallback"] += 1
                        await websocket.send_text(json.dumps({
                            "type": "gaze",
                            "data": fallback,
                            "timestamp": time.time()
                        }))
                    else:
                        if gaze_result.get("tracking"): debug_counters["tracking_true"] += 1
                        if gaze_result.get("fallback"): debug_counters["fallback"] += 1
                        if gaze_result.get("method") == "opencv_no_face": debug_counters["opencv_no_face"] += 1
                        debug_counters["gaze_out"] += 1
                        await websocket.send_text(json.dumps({
                            "type": "gaze",
                            "data": {**gaze_result, "proc_ms": proc_ms},
                            "timestamp": time.time()
                        }))
                        try:
                            ndx0 = gaze_result.get("ndx0"); ndy0 = gaze_result.get("ndy0")
                            last_debug_state = {
                                "dir": gaze_result.get("dir"),
                                "blink": gaze_result.get("blink"),
                                "ear": gaze_result.get("ear"),
                                "ndx0": ndx0 if isinstance(ndx0,(int,float)) else None,
                                "ndy0": ndy0 if isinstance(ndy0,(int,float)) else None,
                                "bias_dx": gaze_result.get("bias_dx"),
                                "bias_dy": gaze_result.get("bias_dy"),
                                "x": gaze_result.get("x"),
                                "y": gaze_result.get("y"),
                                "proc_ms": proc_ms,
                                "enterX": 0.08, "exitX": 0.05, "enterY": 0.08, "exitY": 0.05,
                            }
                        except Exception:
                            pass
                    continue

                # Otherwise assume JSON
                data = msg.get("text") if isinstance(msg, dict) else None
                if data is None:
                    continue
                message = json.loads(data)
                
                if message.get("type") == "frame":
                    # Process frame data
                    frame_data = message.get("data")
                    if frame_data:
                        # Decode base64 frame
                        frame_bytes = base64.b64decode(frame_data)
                        # Optional: downscale large JPEGs before heavy processing
                        try:
                            import io
                            from PIL import Image, ImageOps
                            with Image.open(io.BytesIO(frame_bytes)) as im:
                                im = im.convert('RGB')
                                # Apply EXIF orientation (if present) to get upright image
                                try:
                                    im = ImageOps.exif_transpose(im)
                                except Exception:
                                    pass
                                # Ensure portrait orientation for better face/eye detection
                                if im.width > im.height:
                                    im = im.rotate(90, expand=True)
                                # Mirror for front camera by default (iOS front cameras mirror preview)
                                im = ImageOps.mirror(im)
                                # Limit longest side to ~192px for faster processing (mobile streaming)
                                im.thumbnail((192, 192))
                                buf = io.BytesIO()
                                # Lower quality to reduce bandwidth; still enough detail for eyes
                                im.save(buf, format='JPEG', quality=35)
                                frame_bytes = buf.getvalue()
                                # Save debug frame and meta
                                try:
                                    last_frame_bytes = frame_bytes
                                    last_frame_meta = {
                                        "width": im.width,
                                        "height": im.height,
                                        "timestamp": time.time(),
                                    }
                                except Exception:
                                    pass
                        except Exception:
                            pass
                        
                        # Process gaze
                        start = time.perf_counter()
                        debug_counters["frames_in"] += 1
                        gaze_result = gaze_processor.process_frame(frame_bytes)
                        proc_ms = int((time.perf_counter() - start) * 1000)

                        # If processing failed, emit an error and a lightweight fallback gaze
                        if isinstance(gaze_result, dict) and gaze_result.get("error"):
                            debug_counters["errors"] += 1
                            await websocket.send_text(json.dumps({
                                "type": "error",
                                "message": gaze_result.get("error"),
                                "timestamp": time.time()
                            }))
                            fallback = {
                                "x": 0.5, "y": 0.5, "blink": False,
                                "tracking": False, "fps": gaze_processor.fps,
                                "error": gaze_result.get("error"),
                            }
                            debug_counters["fallback"] += 1
                            await websocket.send_text(json.dumps({
                                "type": "gaze",
                                "data": fallback,
                                "timestamp": time.time()
                            }))
                        else:
                            # Send gaze data back
                            # Track counters
                            if gaze_result.get("tracking"):
                                debug_counters["tracking_true"] += 1
                            if gaze_result.get("fallback"):
                                debug_counters["fallback"] += 1
                            if gaze_result.get("method") == "opencv_no_face":
                                debug_counters["opencv_no_face"] += 1
                            debug_counters["gaze_out"] += 1

                            await websocket.send_text(json.dumps({
                                "type": "gaze",
                                "data": {**gaze_result, "proc_ms": proc_ms},
                                "timestamp": time.time()
                            }))
                            try:
                                # Update last debug state for inspection endpoints
                                ndx0 = gaze_result.get("ndx0")
                                ndy0 = gaze_result.get("ndy0")
                                last_debug_state = {
                                    "dir": gaze_result.get("dir"),
                                    "blink": gaze_result.get("blink"),
                                    "ear": gaze_result.get("ear"),
                                    "ndx0": ndx0 if isinstance(ndx0, (int, float)) else None,
                                    "ndy0": ndy0 if isinstance(ndy0, (int, float)) else None,
                                    "bias_dx": gaze_result.get("bias_dx"),
                                    "bias_dy": gaze_result.get("bias_dy"),
                                    "x": gaze_result.get("x"),
                                    "y": gaze_result.get("y"),
                                    "proc_ms": proc_ms,
                                    "enterX": 0.08, "exitX": 0.05, "enterY": 0.08, "exitY": 0.05,
                                }
                            except Exception:
                                pass
                
                elif message.get("type") == "ping":
                    # Respond to ping
                    await websocket.send_text(json.dumps({
                        "type": "pong",
                        "timestamp": time.time()
                    }))
                    
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON"
                }))
            except Exception as e:
                # Emit error and a fallback gaze to keep the UI responsive
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": str(e)
                }))
                await websocket.send_text(json.dumps({
                    "type": "gaze",
                    "data": {"x": 0.5, "y": 0.5, "blink": False, "tracking": False, "fps": gaze_processor.fps},
                    "timestamp": time.time()
                }))
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)

@app.post("/tts")
async def synthesize_speech(req: TTSRequest):
    """Synthesize speech using gTTS and return MP3 bytes.

    Returns 200 with audio/mpeg on success, 501 if gTTS is unavailable.
    """
    try:
        from gtts import gTTS  # type: ignore
    except Exception as e:
        return JSONResponse(
            status_code=501,
            content={
                "detail": "Text-to-speech not available. Install gTTS (pip install gTTS).",
                "error": str(e),
            },
        )

    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text is required for TTS")

    try:
        tts = gTTS(text=req.text, lang=req.lang or "en")
        buf = BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)

        return StreamingResponse(buf, media_type="audio/mpeg")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {e}")

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Eye Typing Backend API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "suggest": "/lm/suggest",
            "calibration": "/calibration",
            "websocket": "/ws/gaze",
            "tts": "/tts"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
