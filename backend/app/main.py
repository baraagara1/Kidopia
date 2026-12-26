"""Local-development API and static frontend server."""
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from threading import Lock
from typing import Literal
import os, time
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from app.missions import MISSIONS, BY_ID, CLASSES, ACTION_NAMES
from app.services import stgcn
from app.services.motion_feedback import feedback
from app.wonderlab import router as wonderlab_router
app = FastAPI(title="Wonderly Motion Quest")
SESSIONS = {}
LOCK = Lock()
MAX_BYTES = 15 * 1024 * 1024
TTL = 3600
THRESHOLD = float(os.getenv("STGCN_THRESHOLD", "0.80")) # tune on validation set
if not 0 <= THRESHOLD <= 1:
    raise ValueError("STGCN_THRESHOLD must be between 0 and 1")

class Start(BaseModel):
    mission_id: str
    mode: Literal["demo", "model"] = "demo"

class DemoAttempt(BaseModel):
    action: Literal["jumping","jumping_jacks","clapping","squatting","uncertain"]

def get_session(sid):
    s = SESSIONS.get(sid)
    if not s or time.monotonic() - s["created"] > TTL:
        SESSIONS.pop(sid, None)
        raise HTTPException(404, "Session expired or not found. Start a new mission.")
    return s

def state(sid, s):
    m = BY_ID[s["mission"]]
    completed = s["step"] >= len(m["steps"])
    step = None if completed else m["steps"][s["step"]]
    return {"session_id": sid, "mission_id": m["id"], "title": m["title"], "mode": s["mode"],
            "step_index": s["step"], "total_steps": len(m["steps"]), "complete": completed,
            "step": {**step, "action_name": ACTION_NAMES[step["action"]]} if step else None,
            "fact": m["fact"] if completed else None}

def evaluate(sid, action, confidence, source):
    with LOCK:
        s = get_session(sid)
        if s["busy"]: raise HTTPException(409, "Wait for the current attempt.")
        m = BY_ID[s["mission"]]
        if s["step"] >= len(m["steps"]): raise HTTPException(409, "Mission already complete.")
        expected = m["steps"][s["step"]]["action"]
        if action is None or confidence < THRESHOLD: status = "uncertain"
        elif action != expected: status = "retry"
        else:
            s["step"] += 1
            status = "complete" if s["step"] == len(m["steps"]) else "correct"
        payload = state(sid, s)
    msg, msg_source = feedback(status, expected, action)
    return {**payload, "status": status, "detected_action": action, "confidence": confidence,
            "prediction_source": source, "message": msg, "feedback_source": msg_source}

@app.get("/api/health")
def health():
    return {"status": "ok", "model_configured": bool(os.getenv("STGCN_CONFIG") and os.getenv("STGCN_CHECKPOINT")),
            "qwen_configured": bool(os.getenv("QWEN_BASE_URL") and os.getenv("QWEN_MODEL"))}

@app.get("/api/missions")
def missions():
    return [{"id": m["id"], "title": m["title"], "story": m["story"], "emoji": m["emoji"],
             "total_steps": len(m["steps"])} for m in MISSIONS]

@app.post("/api/sessions")
def start(request: Start):
    if request.mission_id not in BY_ID: raise HTTPException(404, "Unknown mission")
    sid = uuid4().hex
    with LOCK:
        for key in list(SESSIONS):
            if time.monotonic() - SESSIONS[key]["created"] > TTL: SESSIONS.pop(key)
        s = {"mission": request.mission_id, "step": 0, "mode": request.mode, "created": time.monotonic(), "busy": False}
        SESSIONS[sid] = s
        return state(sid, s)

@app.post("/api/sessions/{sid}/demo")
def demo(sid: str, request: DemoAttempt):
    with LOCK:
        s = get_session(sid)
        if s["mode"] != "demo": raise HTTPException(409, "Demo cannot advance a model session.")
    return evaluate(sid, None if request.action == "uncertain" else request.action,
                    0.1 if request.action == "uncertain" else 0.99, "simulated")

@app.post("/api/sessions/{sid}/attempt")
def attempt(sid: str, clip: UploadFile = File(...)):
    with LOCK:
        s = get_session(sid)
        if s["mode"] != "model": raise HTTPException(409, "Start a model session for camera inference.")
        if s["busy"] or s["step"] >= len(BY_ID[s["mission"]]["steps"]):
            raise HTTPException(409, "Session is busy or already complete")
        s["busy"] = True
    try:
        extensions = {"video/webm": ".webm", "video/mp4": ".mp4", "video/quicktime": ".mov"}
        suffix = extensions.get((clip.content_type or "").split(";")[0])
        if not suffix: raise HTTPException(415, "Upload WebM, MP4 or MOV video.")
        with TemporaryDirectory(prefix="wonderly-") as tmp:
            p = Path(tmp) / ("clip" + suffix)
            size = 0
            with p.open("wb") as f:
                while chunk := clip.file.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_BYTES: raise HTTPException(413, "Clip is too large.")
                    f.write(chunk)
            if not size: raise HTTPException(400, "Empty clip")
            action, confidence = stgcn.predict_video(p)
        # Temporary video is deleted before feedback generation.
        # No bytes from the clip go to Qwen.
        if action is not None and action not in CLASSES: raise HTTPException(500, "Unknown model class")
    except stgcn.ModelUnavailable as e:
        raise HTTPException(503, str(e)) from e
    finally:
        clip.file.close()
        with LOCK: s["busy"] = False
    return evaluate(sid, action, confidence, "stgcn")
from app.magic_colors import router as magic_colors_router
app.include_router(wonderlab_router)
from app.seek_learn import router as seek_learn_router        # Eya Riahi, Objective 1
from app.creature_lab import router as creature_lab_router    # Eya Riahi, Objective 2
app.include_router(seek_learn_router)
app.include_router(creature_lab_router)

frontend = Path(__file__).resolve().parents[2] / "frontend"

app.mount("/", StaticFiles(directory=str(frontend), html=True), name="frontend")