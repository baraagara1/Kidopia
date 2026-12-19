"""Magic Colors endpoint in the existing main FastAPI server."""
import base64
import json
import os
import random
import subprocess
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO

from fastapi import APIRouter, File, HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

router = APIRouter(prefix="/api/magic-colors")
ROOT = Path(__file__).resolve().parents[1]
COLOR_PYTHON = ROOT / ".venv_color" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
LOCK = threading.Lock()
MAX_BYTES = 10 * 1024 * 1024


def run_stage(stage, work, seed=123):
    args = [str(COLOR_PYTHON), "-m", "app.services.magic_colors_worker", stage, str(work)]
    if stage in ("v1", "v2"):
        args.append(str(seed))
    print(f"[Magic Colors] {stage}", flush=True)
    try:
        subprocess.run(args, cwd=ROOT, check=True, timeout=240)
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(504, "The coloring took too long. Please try again.") from exc
    except subprocess.CalledProcessError as exc:
        raise HTTPException(422, "I couldn't make a clear color quiz from that drawing. Try a simple sketch.") from exc


def data_url(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


@router.post("/quiz")
def create_quiz(clip: UploadFile = File(...)):
    try:
        if not COLOR_PYTHON.is_file():
            raise HTTPException(503, "The coloring environment is not installed.")
        raw = clip.file.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise HTTPException(413, "Choose an image smaller than 10 MB.")
        if not raw:
            raise HTTPException(400, "Choose a drawing first.")
        if not LOCK.acquire(blocking=False):
            raise HTTPException(409, "Magic Colors is busy. Please wait a moment.")
        try:
            with TemporaryDirectory(prefix="wonderly-colors-") as tmp:
                work = Path(tmp)
                try:
                    with Image.open(BytesIO(raw)) as img:
                        if img.format not in {"PNG", "JPEG", "WEBP", "BMP"}:
                            raise HTTPException(415, "Choose a PNG, JPG, WEBP or BMP picture.")
                        if img.width * img.height > 25_000_000:
                            raise HTTPException(413, "That picture is too large.")
                        img = ImageOps.exif_transpose(img).convert("RGBA")
                        img.thumbnail((1024, 1024))
                        background = Image.new("RGBA", img.size, "white")
                        background.alpha_composite(img)
                        background.convert("RGB").save(work / "original.png")
                except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
                    raise HTTPException(422, "I couldn't open that picture.") from exc

                run_stage("plan", work)
                plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
                verified = {}
                for seed in (123, 321):
                    run_stage("v2", work, seed)
                    run_stage("v1", work, seed)
                    run_stage("verify", work)
                    verified = json.loads((work / "verified.json").read_text(encoding="utf-8"))
                    if all(verified.get(k) is True for k in ("first_correct", "second_different", "same_drawing", "child_appropriate")):
                        break
                else:
                    raise HTTPException(422, "I couldn't make two clear, different colorings. Try another drawing.")
                choices = [(data_url(work / "v2.png"), True), (data_url(work / "v1.png"), False)]
                random.shuffle(choices)
                return {
                    "original": data_url(work / "original.png"),
                    "options": [a[0] for a in choices],
                    "correct_index": next(i for i, a in enumerate(choices) if a[1]),
                    "question": f"Which picture shows the usual color of the {plan['target']}?",
                    "explanation": f"The {plan['target']} is usually {plan['correct_color']}."
                }
        finally:
            LOCK.release()
    finally:
        clip.file.close()
