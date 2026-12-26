"""Quick test of the online AI (Gemini) used by Seek & Learn and Creature Lab.
Run from the backend folder:   .\\.venv\\Scripts\\python.exe kidopia_diag.py
It never prints your token."""
import base64
import io

import httpx
from PIL import Image

from app.services.kidopia_llm import BASE_URL, CREATURE_MODEL, FALLBACK_MODELS, VISION_MODEL, _token

token = _token()
print("Server :", BASE_URL)
print("Token  :", f"OK ({len(token)} characters)" if token else "MISSING")
headers = {"Authorization": f"Bearer {token}"}


def show(title, body):
    print(f"\n===== {title} =====")
    try:
        r = httpx.post(f"{BASE_URL}/chat/completions", headers=headers, json=body, timeout=60)
        print("HTTP", r.status_code)
        print(r.text[:600])
    except Exception as e:                       # noqa: BLE001 (diagnostic script)
        print("ERROR:", type(e).__name__, e)


for model in [CREATURE_MODEL] + FALLBACK_MODELS:
    show(f"text  {model}", {"model": model, "max_tokens": 30,
                            "messages": [{"role": "user", "content": 'Reply with the JSON {"animal": "bear"}'}]})

buf = io.BytesIO()
Image.new("RGB", (64, 64), (30, 200, 200)).save(buf, "JPEG")
img = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
for model in [VISION_MODEL] + FALLBACK_MODELS:
    show(f"photo {model}", {"model": model, "max_tokens": 30, "messages": [{"role": "user", "content": [
        {"type": "text", "text": "What colour is this image? One word."},
        {"type": "image_url", "image_url": {"url": img}}]}]})

try:
    r = httpx.get(f"{BASE_URL}/models", headers=headers, timeout=60)
    ids = [m.get("id") for m in r.json().get("data", [])]
    print("\n===== available models containing flash =====")
    print([i for i in ids if i and "flash" in i][:60])
except Exception as e:                           # noqa: BLE001
    print("\nmodels list: ERROR", e)
