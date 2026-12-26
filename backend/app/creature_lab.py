"""Creature Lab API (Eya Riahi, Objective 2).

1. POST /api/creature-lab/start       a habitat (random or chosen) and the 4 body parts to choose
2. POST /api/creature-lab/ideas       4 animal ideas for one body part (some adapted, some not)
3. POST /api/creature-lab/answer      the child's word -> AI translation -> AI judge (+ hint, + solution at the last try)
4. POST /api/creature-lab/draw        Stable Diffusion 1.5 + our cartoon LoRA draws the creature, CLIP keeps the best
"""
import base64
import os
import random
import re
import threading
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import creature_teacher as teacher
from app.services import kidopia_image_api as images
from app.services import kidopia_vision_client as vision
from app.services.kidopia_llm import LLMUnavailable

router = APIRouter(prefix="/api/creature-lab")
MAX_TRIES = 3
DRAW_LOCK = threading.Lock()


class Start(BaseModel):
    habitat: str | None = None


class PartRequest(BaseModel):
    habitat: str
    part: str


class Answer(PartRequest):
    answer: str = Field(min_length=1, max_length=60)
    tried: list[str] = Field(default_factory=list, max_length=MAX_TRIES)


class Draw(BaseModel):
    habitat: str
    name: str = Field(default="Kidopia", max_length=30)
    traits: list[str] = Field(min_length=1, max_length=6)


def check(habitat, part=None):
    if habitat not in teacher.HABITATS:
        raise HTTPException(404, "Unknown habitat")
    if part is not None and part not in teacher.PARTS:
        raise HTTPException(404, "Unknown body part")


@router.get("/habitats")
def habitats():
    return [{"key": k, "title": t} for k, (t, _) in teacher.HABITATS.items()]


@router.post("/start")
def start(req: Start):
    habitat = req.habitat if req.habitat in teacher.HABITATS else random.choice(list(teacher.HABITATS))
    return {"habitat": habitat, "title": teacher.HABITATS[habitat][0],
            "parts": [{"key": p, "label": teacher.PART_LABEL[p]} for p in teacher.PARTS], "max_tries": MAX_TRIES}


@router.post("/ideas")
def ideas(req: PartRequest):
    check(req.habitat, req.part)
    try:
        return {"ideas": teacher.ideas(req.part, req.habitat)}
    except LLMUnavailable as e:
        raise HTTPException(503, str(e)) from e


@router.post("/answer")
def answer(req: Answer):
    check(req.habitat, req.part)
    label = teacher.PART_LABEL[req.part]
    try:
        animal, language = teacher.understand(req.answer)
        if animal is None:
            return {"status": "unknown", "message": f"🤔 I don't know the animal '{req.answer}'. Try another one!",
                    "tried": req.tried}
        verdict = teacher.judge(animal, req.part, req.habitat)
        if verdict is None:
            return {"status": "unknown", "animal": animal, "message": "🤔 I need to think again... try another animal!",
                    "tried": req.tried}
        base = {"animal": animal, "language": language, "thinking": verdict.get("thinking")}
        if teacher.yes(verdict["helps"]):
            return {**base, "status": "correct", "message": f"✅ Great choice, the {label} of a {animal}! {verdict['explanation']}",
                    "choice": {"part": req.part, "animal": animal, "why": verdict["explanation"],
                               "drawing": verdict.get("drawing") or f"{animal} {req.part}"}, "tried": req.tried}
        tried = req.tried + [animal]
        result = {**base, "status": "wrong", "tried": tried,
                  "message": f"❌ Hmm, the {label} of a {animal} is not a good idea here: {verdict['explanation']}"}
        if len(tried) < MAX_TRIES:
            result["hint"] = teacher.hint(req.part, req.habitat, tried)
        else:
            s = teacher.solution(req.part, req.habitat, tried)
            if s:
                result["solution"] = {"part": req.part, "animal": str(s["animal"]).lower(), "why": s["explanation"],
                                      "drawing": s.get("drawing") or f"{s['animal']} {req.part}"}
        return result
    except LLMUnavailable as e:
        raise HTTPException(503, str(e)) from e


@router.post("/draw-prompt")
def draw_prompt(req: Draw):
    """Prompt for the online drawing (Puter, in the browser): fast on any laptop."""
    check(req.habitat)
    traits = [re.sub(r"[^\w\s,'-]", "", t)[:60] for t in req.traits]
    return {"prompt": teacher.drawing_prompt(req.habitat, traits) + ", kidopia cartoon style, soft colours",
            "negative_prompt": NEGATIVE, "name": req.name.strip() or "Kidopia"}


NEGATIVE = ("scary, creepy, uncanny, horror, angry, sharp teeth, claws, dark, blood, realistic, photorealistic, "
            "3D render, detailed realistic fur, human hands, text, letters, watermark, several creatures, "
            "deformed, extra heads, wooden table, mockup, ordinary real animal, missing features")


@router.post("/draw")
def draw(req: Draw):
    """0) OpenAI image (if key)  1) Gemini image  2) our SD 1.5 + LoRA on Colab GPU  3) our SD 1.5 + LoRA here."""
    check(req.habitat)
    traits = [re.sub(r"[^\w\s,'-]", "", t)[:60] for t in req.traits]
    name = req.name.strip() or "Kidopia"
    if not DRAW_LOCK.acquire(blocking=False):
        raise HTTPException(409, "Kidopia is already drawing. Please wait a moment.")
    try:
        description = teacher.image_description(req.habitat, traits)
        if images.openai_key():
            try:
                image, model = images.openai_image(description)
                return {"image": image, "scores": None, "lora": False, "device": model, "drawings": 1,
                        "name": name, "source": "openai"}
            except images.DrawFailed as e:
                images.log(f"OpenAI drawing failed ({e}), trying Gemini")
        if os.getenv("KIDOPIA_DRAW", "gemini") == "gemini":
            try:
                image, model = images.gemini_image(description)
                return {"image": image, "scores": None, "lora": False, "device": model, "drawings": 1,
                        "name": name, "source": "gemini"}
            except images.DrawFailed as e:
                images.log(f"Gemini drawing failed ({e}), trying our model")
        prompt = teacher.drawing_prompt(req.habitat, traits)
        try:
            image, info = images.colab_image(prompt, traits)
            return {"image": image, "scores": info.get("scores"), "lora": True, "device": "colab-gpu",
                    "drawings": info.get("drawings", 1), "name": name, "source": "colab"}
        except images.DrawFailed as e:
            images.log(f"Colab not used ({e}), drawing on this computer")
        with TemporaryDirectory(prefix="kidopia-creature-") as tmp:
            out = Path(tmp) / "creature.png"
            try:
                result = vision.draw_creature(prompt, traits, out)
            except vision.VisionUnavailable as e:
                raise HTTPException(503, str(e)) from e
            if result.get("blocked"):
                raise HTTPException(422, "The drawing was blocked by the safety filter. Please try again.")
            image = "data:image/png;base64," + base64.b64encode(out.read_bytes()).decode("ascii")
        return {"image": image, "scores": result["scores"], "lora": result["lora"], "device": result["device"],
                "drawings": result["drawings"], "name": name, "source": "local"}
    finally:
        DRAW_LOCK.release()
