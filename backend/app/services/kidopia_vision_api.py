"""Seek & Learn photo reading with an online vision model (fast on any laptop).

Photo -> the vision model lists the objects, their material and where they are.
Same output as the local worker (kidopia_worker.analyze), so the rest of the game does not change.
"""
import sys
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from app.services.kidopia_llm import VISION_MODEL, ask_json_image

class NoAnswer(RuntimeError):
    """The online model did not answer in a usable way (the game then uses our local models)."""


MATERIALS = ["wood", "plastic", "metal", "glass", "fabric", "paper", "cardboard", "stone", "ceramic",
             "rubber", "leather", "foam", "wax", "food"]

SYSTEM = ("You are the eyes of Kidopia, a science game for children. You look at a photo taken by a child "
          "and you describe the real objects you see, precisely and honestly.")

PROMPT = (
    "List the main objects in this photo (max 4, the biggest and clearest first). Ignore the background "
    "(table, floor, wall) unless it is the only object.\n"
    "For each object give:\n"
    "- label: its usual English name, 1 or 2 words, lowercase (example: spoon, plastic bottle, teddy bear)\n"
    f"- material: what it is MADE of, one of {', '.join(MATERIALS)} (food for things you eat), or unsure\n"
    "- confidence: from 0 to 1, how sure you are about the material\n"
    "- box: [x1, y1, x2, y2] position in the photo, each number from 0 to 1000\n"
    "Also say face = true if a human face is visible (hands are OK).\n"
    'JSON format: {"face": false, "objects": [{"label": "...", "material": "...", "confidence": 0.9, "box": [0, 0, 1000, 1000]}]}')


def _box(b, w, h):
    try:
        x1, y1, x2, y2 = (max(0.0, min(1000.0, float(v))) for v in b)
        if x2 <= x1 or y2 <= y1:
            raise ValueError
        return [round(x1 * w / 1000), round(y1 * h / 1000), round(x2 * w / 1000), round(y2 * h / 1000)]
    except (TypeError, ValueError):
        return None


def analyze(image_path):
    with Image.open(image_path) as img:
        img = img.convert("RGB")
    w, h = img.size
    small = img.copy()
    small.thumbnail((768, 768))                    # smaller photo = faster upload, enough for the model
    with TemporaryDirectory(prefix="kidopia-vision-") as tmp:
        path = Path(tmp) / "photo.jpg"
        small.save(path, quality=88)
        d = ask_json_image(VISION_MODEL, SYSTEM, PROMPT, path, ["objects"])
    objects = []
    for o in (d or {}).get("objects", [])[:4]:
        if not isinstance(o, dict) or not str(o.get("label", "")).strip():
            continue
        material = str(o.get("material", "unsure")).strip().lower()
        if material not in MATERIALS:
            material = "unsure"
        try:
            conf = max(0.0, min(1.0, float(o.get("confidence", 0.6))))
        except (TypeError, ValueError):
            conf = 0.6
        objects.append({"label": str(o["label"]).strip().lower()[:40], "det": 1.0, "material": material,
                        "material_conf": round(conf, 2), "box": _box(o.get("box"), w, h)})
    if d is None:
        print("[kidopia-vision] the vision model gave no readable answer", file=sys.stderr)
        raise NoAnswer("the online vision model gave no readable answer")
    face = bool(d and str(d.get("face", "")).lower() in ("true", "1", "yes"))
    return {"objects": objects, "width": w, "height": h, "person_face": face and not objects}
