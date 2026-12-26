"""AI for Seek & Learn and Creature Lab, through an online OpenAI-compatible API.

Default: Google Gemini (free tier, no credit card), through its OpenAI-compatible endpoint.
The AI runs on Google's servers, so it is fast even on a laptop without GPU.

Your key (aistudio.google.com/apikey -> Create API key) is read from:
    1. the environment variable KIDOPIA_LLM_API_KEY, or
    2. the file backend/gemini_key.txt   (ignored by git: never push your key!)

Other settings (optional environment variables):
    KIDOPIA_LLM_BASE_URL     default https://generativelanguage.googleapis.com/v1beta/openai
    KIDOPIA_SEEK_MODEL       default gemini-flash-lite-latest   (Seek & Learn judge)
    KIDOPIA_CREATURE_MODEL   default gemini-flash-lite-latest   (Creature Lab teacher)
    KIDOPIA_VISION_MODEL     default gemini-flash-lite-latest   (reads the photo)
    KIDOPIA_FALLBACK_MODELS  tried if a model fails (default gemini-3.5-flash-lite,gemini-3.5-flash)
    KIDOPIA_LLM_TIMEOUT      seconds, default 90
To go back to local Ollama: KIDOPIA_LLM_BASE_URL=http://127.0.0.1:11434/v1 and the models phi3.5 / qwen2.5:3b.
"""
import base64
import json
import os
import re
import sys
import time
from pathlib import Path

import httpx

BASE_URL = os.getenv("KIDOPIA_LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai").rstrip("/")
SEEK_MODEL = os.getenv("KIDOPIA_SEEK_MODEL", "gemini-flash-lite-latest")
CREATURE_MODEL = os.getenv("KIDOPIA_CREATURE_MODEL", "gemini-flash-lite-latest")
VISION_MODEL = os.getenv("KIDOPIA_VISION_MODEL", "gemini-flash-lite-latest")
TIMEOUT = float(os.getenv("KIDOPIA_LLM_TIMEOUT", "90"))
TOKEN_FILE = Path(__file__).resolve().parents[2] / "gemini_key.txt"


class LLMUnavailable(RuntimeError):
    """The AI service cannot be reached, or the token / model is wrong."""


class Busy(RuntimeError):
    """The free servers are busy (HTTP 429 / 5xx): try another model or try again a bit later."""


def _token():
    key = os.getenv("KIDOPIA_LLM_API_KEY", "").strip()
    if not key and TOKEN_FILE.exists():
        key = TOKEN_FILE.read_text(encoding="utf-8").strip()
    return key


def _post(model, messages, max_tokens, temperature):
    headers = {}
    if (key := _token()):
        headers["Authorization"] = f"Bearer {key}"
    elif "googleapis.com" in BASE_URL:
        raise LLMUnavailable("Gemini key missing: create one on aistudio.google.com/apikey and paste it in backend/gemini_key.txt")
    # thinking models use tokens to think before answering: leave them enough room, or the JSON is cut
    body = {"model": model, "messages": messages, "max_tokens": max(2048, max_tokens * 4),
            "temperature": temperature, "response_format": {"type": "json_object"}}
    try:
        r = httpx.post(f"{BASE_URL}/chat/completions", headers=headers, timeout=TIMEOUT, json=body)
        if r.status_code == 400:                                 # this model refuses JSON mode: ask once without it
            body.pop("response_format")
            r = httpx.post(f"{BASE_URL}/chat/completions", headers=headers, timeout=TIMEOUT, json=body)
    except httpx.TimeoutException as e:
        raise Busy(f"{model}: no answer in {TIMEOUT:.0f} s") from e
    except httpx.HTTPError as e:
        raise LLMUnavailable(f"The AI service is not reachable ({BASE_URL}). Check the internet connection.") from e
    if r.status_code in (401, 402, 403):
        raise LLMUnavailable("The AI service refused the key (wrong key, or a paid plan is required).")
    if r.status_code == 429 or r.status_code >= 500:
        raise Busy(f"{model}: HTTP {r.status_code} (busy)")
    if r.status_code == 404:
        raise LLMUnavailable(f"The model '{model}' was not found on {BASE_URL}.")
    if r.status_code >= 400:
        print(f"[kidopia-llm] HTTP {r.status_code}: {r.text[:300]}", file=sys.stderr)
    r.raise_for_status()
    msg = r.json()["choices"][0]["message"]
    content = msg.get("content")
    if isinstance(content, list):                                # some servers return content parts
        content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
    return content or ""


def _flatten(d, out=None):
    """Small models sometimes nest the answer ({"step 3": {"animal": "bear"}}) or change
    the case of a key ("Animal"): collect every key at any depth, in lowercase."""
    out = {} if out is None else out
    for k, v in d.items():
        if isinstance(v, dict):
            _flatten(v, out)
        else:
            out.setdefault(str(k).strip().lower().replace(" ", "_"), v)
    return out


def _read_json(text, keys, flat=True):
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)     # reasoning models
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        print(f"[kidopia-llm] no JSON in answer: {text[:300]!r}", file=sys.stderr)
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        print(f"[kidopia-llm] unreadable JSON: {text[:300]!r}", file=sys.stderr)
        return None
    if isinstance(d, dict):
        if flat:
            d = _flatten(d)
        if all(k in d for k in keys):
            return d
    print(f"[kidopia-llm] missing {keys} in: {text[:300]!r}", file=sys.stderr)
    return None


# If a model is not available (name changed, refuses photos...), the next one is tried.
FALLBACK_MODELS = [m.strip() for m in os.getenv("KIDOPIA_FALLBACK_MODELS",
                                                "gemini-3.5-flash-lite,gemini-3.5-flash").split(",") if m.strip()]
_DEAD = set()    # models that failed with an HTTP error in this session


def _ask(model, messages, keys, max_tokens, flat=True, kind="text"):
    models = [model] + [m for m in FALLBACK_MODELS if m != model]
    models = [m for m in models if (m, kind) not in _DEAD] or [model]
    last_error = None
    for round_ in range(3):                      # busy servers: 3 rounds over all models, with a pause
        if round_:
            time.sleep(2 * round_)
        for m in models:
            if (m, kind) in _DEAD:
                continue
            try:
                text = _post(m, messages, max_tokens, 0.0 if round_ == 0 else 0.5)
            except Busy as e:
                print(f"[kidopia-llm] {e}", file=sys.stderr)
                last_error = e
                continue                         # busy now, maybe free in a moment: NOT removed
            except httpx.HTTPStatusError:
                print(f"[kidopia-llm] {m}: refused this request", file=sys.stderr)
                _DEAD.add((m, kind))
                continue
            except LLMUnavailable as e:
                if "not found" not in str(e):
                    raise                        # no internet / bad key: no other model will work
                print(f"[kidopia-llm] {e}", file=sys.stderr)
                last_error = e
                _DEAD.add((m, kind))
                continue
            d = _read_json(text, keys, flat)
            if d is not None:
                if m != model:
                    print(f"[kidopia-llm] answered by fallback model {m}", file=sys.stderr)
                return d
    if isinstance(last_error, Busy):
        raise LLMUnavailable("The free AI servers are very busy right now. Wait a few seconds and try again.")
    if last_error and all((m, kind) in _DEAD for m in models):
        raise last_error
    return None


def ask_json(model, system, user, keys, max_tokens=300):
    """Ask for a JSON object; if it cannot be read, ask again with a little randomness."""
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": user + "\nAnswer ONLY with the JSON object, nothing else."}]
    return _ask(model, messages, keys, max_tokens)


def ask_json_image(model, system, user, image_path, keys, max_tokens=500):
    """Same as ask_json, with one photo (sent as a JPEG data URL)."""
    data = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": [
                    {"type": "text", "text": user + "\nAnswer ONLY with the JSON object, nothing else."},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}}]}]
    return _ask(model, messages, keys, max_tokens, flat=False, kind="image")


def yes(x):
    return x is True or str(x).strip().lower() in ("true", "yes", "1")
