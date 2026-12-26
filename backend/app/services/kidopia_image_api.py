"""Creature Lab drawings without GPU on this computer.

Order (first one that works):
  0. OpenAI image model (paid, a few cents per image), only if backend/openai_key.txt exists
  1. Gemini image model (same key as the text AI, backend/gemini_key.txt): understands a normal description
  2. our Stable Diffusion 1.5 + cartoon LoRA on a free Colab GPU (colab/Kidopia_Drawing_Server.ipynb),
     if its https://....gradio.live link is in backend/colab_url.txt
  3. (in creature_lab.py) our model on this computer, slow
"""
import base64
import os
import sys
from pathlib import Path

import httpx

from app.services.kidopia_llm import TIMEOUT, _token

GEMINI = "https://generativelanguage.googleapis.com/v1beta"
IMAGE_MODEL = os.getenv("KIDOPIA_IMAGE_MODEL", "")          # empty = found automatically
COLAB_FILE = Path(__file__).resolve().parents[2] / "colab_url.txt"
OPENAI_FILE = Path(__file__).resolve().parents[2] / "openai_key.txt"
OPENAI_MODELS = [m.strip() for m in os.getenv(
    "KIDOPIA_OPENAI_IMAGE_MODELS", "gpt-image-2.5-flare,gpt-image-2.5-sunburst,gpt-image-2").split(",") if m.strip()]
OPENAI_QUALITY = os.getenv("KIDOPIA_OPENAI_QUALITY", "medium")      # low = cheapest, medium, high
_found = {}


class DrawFailed(RuntimeError):
    pass


def log(msg):
    print(f"[kidopia-draw] {msg}", file=sys.stderr, flush=True)


def _image_models(headers):
    """Gemini image models available for this key (their names change over time)."""
    if "list" not in _found:
        names = []
        try:
            r = httpx.get(f"{GEMINI}/models?pageSize=200", headers=headers, timeout=30)
            for m in r.json().get("models", []):
                name = m.get("name", "").removeprefix("models/")
                if "image" in name and "generateContent" in m.get("supportedGenerationMethods", []) \
                        and "imagen" not in name:
                    names.append(name)
        except (httpx.HTTPError, ValueError) as e:
            log(f"cannot list Gemini models: {e}")
        names.sort(key=lambda n: ("preview" in n, "pro" in n, n))   # stable + cheap first
        _found["list"] = names
        log(f"Gemini image models: {names}")
    return _found["list"]


def gemini_image(description):
    key = _token()
    if not key:
        raise DrawFailed("no Gemini key")
    headers = {"x-goog-api-key": key}
    models = [IMAGE_MODEL] if IMAGE_MODEL else _image_models(headers)
    if not models:
        raise DrawFailed("no Gemini image model available for this key")
    body = {"contents": [{"parts": [{"text": description}]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}}
    for model in models:
        try:
            r = httpx.post(f"{GEMINI}/models/{model}:generateContent", headers=headers, json=body,
                           timeout=max(TIMEOUT, 120))
        except httpx.HTTPError as e:
            log(f"{model}: {e}")
            continue
        if r.status_code != 200:
            log(f"{model}: HTTP {r.status_code} {r.text[:200]}")
            continue
        for cand in r.json().get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                data = part.get("inlineData") or part.get("inline_data")
                if data and data.get("data"):
                    mime = data.get("mimeType") or data.get("mime_type") or "image/png"
                    log(f"drawn by {model}")
                    return f"data:{mime};base64,{data['data']}", model
        log(f"{model}: answered without an image")
    raise DrawFailed("Gemini did not draw")


def openai_key():
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key and OPENAI_FILE.exists():
        key = OPENAI_FILE.read_text(encoding="utf-8").strip()
    return key


def openai_image(description):
    key = openai_key()
    if not key:
        raise DrawFailed("no OpenAI key")
    headers = {"Authorization": f"Bearer {key}"}
    for model in OPENAI_MODELS:
        body = {"model": model, "prompt": description, "size": "1024x1024", "quality": OPENAI_QUALITY, "n": 1}
        try:
            r = httpx.post("https://api.openai.com/v1/images/generations", headers=headers, json=body, timeout=180)
            if r.status_code == 400 and "quality" in r.text:               # this model has other quality names
                body.pop("quality")
                r = httpx.post("https://api.openai.com/v1/images/generations", headers=headers, json=body, timeout=180)
        except httpx.HTTPError as e:
            log(f"OpenAI {model}: {e}")
            continue
        if r.status_code != 200:
            log(f"OpenAI {model}: HTTP {r.status_code} {r.text[:200]}")
            if r.status_code in (401, 429) and "quota" in r.text.lower() or r.status_code == 401:
                break                                                         # bad key / no credit: stop
            continue
        item = (r.json().get("data") or [{}])[0]
        if item.get("b64_json"):
            log(f"drawn by OpenAI {model}")
            return f"data:image/png;base64,{item['b64_json']}", model
        if item.get("url"):
            img = httpx.get(item["url"], timeout=60).content
            return "data:image/png;base64," + base64.b64encode(img).decode("ascii"), model
    raise DrawFailed("OpenAI did not draw")


def colab_image(prompt, traits):
    url = os.getenv("KIDOPIA_COLAB_URL", "").strip()
    if not url and COLAB_FILE.exists():
        url = COLAB_FILE.read_text(encoding="utf-8").strip()
    if not url:
        raise DrawFailed("no Colab link")
    try:
        from gradio_client import Client
    except ImportError as e:
        raise DrawFailed("gradio_client is not installed (pip install gradio_client)") from e
    try:
        path, info = Client(url, verbose=False).predict(prompt, " | ".join(traits), api_name="/draw")
    except Exception as e:                                          # noqa: BLE001 (any network / server error)
        raise DrawFailed(f"Colab server: {e}") from e
    if not path or (isinstance(info, dict) and info.get("blocked")):
        raise DrawFailed("Colab drawing blocked")
    data = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}", info
