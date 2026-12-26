"""Seek & Learn API (Eya Riahi, Objective 1).

1. GET  /api/seek-learn/lessons                 the 11 lessons
2. GET  /api/seek-learn/lessons/{key}           one lesson and its missions
3. POST /api/seek-learn/analyze                 photo -> objects seen (detector + CLIP + material model)
4. POST /api/seek-learn/judge                   chosen object + mission -> AI decision, explanation, hint
5. POST /api/seek-learn/experiment              bowl-of-water test -> AI explanation
The photo stays on this computer: it is deleted after the analysis and never sent to the LLM.
"""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from app.seek_lessons import LESSONS, lessons_summary
from app.services import kidopia_vision_client as vision
from app.services import seek_judge
from app.services.kidopia_llm import LLMUnavailable

router = APIRouter(prefix="/api/seek-learn")
MAX_BYTES = 10 * 1024 * 1024
MAX_TRIES = 3


class Judge(BaseModel):
    lesson: str
    mission: int = Field(ge=0)
    label: str = Field(min_length=1, max_length=60)
    material: str | None = Field(default=None, max_length=30)
    tried: list[str] = Field(default_factory=list, max_length=MAX_TRIES)


class Experiment(BaseModel):
    lesson: str
    mission: int = Field(ge=0)
    label: str = Field(min_length=1, max_length=60)
    material: str | None = Field(default=None, max_length=30)
    floated: bool


def get_mission(lesson, index):
    L = LESSONS.get(lesson)
    if L is None:
        raise HTTPException(404, "Unknown lesson")
    if index >= len(L["missions"]):
        raise HTTPException(404, "Unknown mission")
    return L, L["missions"][index]


@router.get("/lessons")
def lessons():
    return lessons_summary()


@router.get("/lessons/{key}")
def lesson(key: str):
    L = LESSONS.get(key)
    if L is None:
        raise HTTPException(404, "Unknown lesson")
    return {"key": key, "title": L["title"], "intro": L["intro"], "experiment": L["experiment"],
            "conclusion": L["conclusion"], "missions": [{"index": i, "text": m["text"]} for i, m in enumerate(L["missions"])]}


@router.post("/analyze")
def analyze(photo: UploadFile = File(...)):
    raw = photo.file.read(MAX_BYTES + 1)
    if not raw:
        raise HTTPException(400, "Take a photo first.")
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Choose a photo smaller than 10 MB.")
    try:
        with Image.open(BytesIO(raw)) as img:
            if img.format not in {"PNG", "JPEG", "WEBP", "BMP"}:
                raise HTTPException(415, "Choose a PNG, JPG, WEBP or BMP photo.")
            img.load()
            img = img.convert("RGB")
    except (UnidentifiedImageError, OSError) as e:
        raise HTTPException(415, "This file is not a photo.") from e
    with TemporaryDirectory(prefix="kidopia-seek-") as tmp:
        path = Path(tmp) / "photo.jpg"
        img.save(path, quality=92)
        try:
            result = vision.analyze_photo(path)
        except vision.VisionUnavailable as e:
            raise HTTPException(503, str(e)) from e
    if result["person_face"] and not result["objects"]:
        return {**result, "status": "face",
                "message": "I can see a person! Please take a photo of the object only, without a face. 🙈"}
    return {**result, "status": "choose" if len(result["objects"]) > 1 else "ok"}


@router.post("/judge")
def judge(req: Judge):
    L, mission = get_mission(req.lesson, req.mission)
    try:
        ok, message = seek_judge.check(req.label, req.material, mission)
        tried = req.tried + ([seek_judge.thing(req.label, req.material)] if ok is not True else [])
        last_try = len(tried) >= MAX_TRIES
        tip = seek_judge.hint(mission, tried) if ok is not True else None
    except LLMUnavailable as e:
        raise HTTPException(503, str(e)) from e
    floats = dict(mission["conds"]).get("floats")
    return {"status": "correct" if ok else ("uncertain" if ok is None else "wrong"),
            "message": message, "hint": tip, "tried": tried, "last_try": last_try and ok is not True,
            "experiment": bool(ok and L["experiment"] and floats is not None),
            "model": seek_judge.SEEK_MODEL}


@router.post("/experiment")
def experiment(req: Experiment):
    _, mission = get_mission(req.lesson, req.mission)
    expected = dict(mission["conds"]).get("floats")
    if expected is None:
        raise HTTPException(409, "This mission has no water experiment.")
    try:
        return {"message": seek_judge.experiment(req.label, req.material, expected, req.floated)}
    except LLMUnavailable as e:
        raise HTTPException(503, str(e)) from e
