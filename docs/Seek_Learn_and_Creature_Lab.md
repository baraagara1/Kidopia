# Seek & Learn and Creature Lab (Eya Riahi)

Two activities added to Wonderly. They follow the same structure as WonderLab and Magic Colors:
one FastAPI router per activity, services in `backend/app/services`, heavy AI in the `.venv_color`
environment through a worker process, and an OpenAI-compatible LLM endpoint. **No API key, everything runs locally.**

## Objective 1 — Seek & Learn (`/seek-learn.html`, API `/api/seek-learn`)

| Step | Model | Input → Output |
|---|---|---|
| 1. Find objects | Faster R-CNN ResNet50-FPN v2 (COCO, pre-trained) | photo → boxes + COCO names |
| 2. Privacy + better name | CLIP ViT-B/32 (zero-shot) | crop → "hand or face?", more precise name (vocabulary of names only) |
| 3. Material | **DINOv2 ViT-S/14 fine-tuned by us on MINC-2500** (87.2 %; CLIP 85.1 %, MobileNetV2 66.8 %) | crop (3×3 tile vote) → material + confidence |
| 4. Judge + explanation | **Phi-3.5-mini** (open-source LLM, 87.5 % vs if/else rules 85 %, Qwen2.5-3B 80 %, Qwen2.5-7B 82.5 %) | object + material + mission → yes/no + explanation for a child, hint |

Weights: the LLM estimates grams, Python compares with the light/heavy limits.

## Objective 2 — Creature Lab (`/creature-lab.html`, API `/api/creature-lab`)

| Step | Model | Input → Output |
|---|---|---|
| 1. Understand the child | **Qwen2.5-3B** (AI translation, no dictionary) | "jmal", "chameau", "camel" → camel |
| 2. Judge each body part | **Qwen2.5-3B** habitat model v2 (100 % vs data models 81 %, Qwen 1.5B 77 %) | animal + body part + habitat → explanation THEN helps yes/no, hint, solution after 3 tries |
| 3. Draw | **Stable Diffusion 1.5 + our cartoon LoRA** | habitat + chosen traits → drawing |
| 4. Keep the best drawing | CLIP | drawings → scores (cute, one creature, traits) |

## Fast mode (default): online AI

On a laptop without GPU the local models are slow, so by default the AI runs online:

| Part | Default (online) | Fallback (local) |
|---|---|---|
| Judge, translation, hints | Google Gemini Flash Lite (free tier, no card) | Ollama: set `KIDOPIA_LLM_BASE_URL=http://127.0.0.1:11434/v1` |
| Photo reading | Google Gemini Flash (vision) | automatic if the online answer fails, or `KIDOPIA_VISION=local` |
| Drawing | Puter.js `txt2img` in the browser | automatic: SD 1.5 + our cartoon LoRA |

Setup: create a key on aistudio.google.com/apikey and paste it alone in `backend/gemini_key.txt`
(this file is in `.gitignore`: never push it). Test with `.\.venv\Scripts\python.exe kidopia_diag.py`.

## Setup (once, local models)

1. Run `setup.ps1` as usual (it now also installs `peft` in `.venv_color`, needed to load the LoRA).
2. Install **Ollama** (https://ollama.com/download), then in PowerShell:
   ```powershell
   ollama pull phi3.5
   ollama pull qwen2.5:3b
   ```
3. Copy our two trained files into `backend/models/` (they are ignored by git, too big):
   - `kidopia_material_model.pt` (material model, DINOv2)
   - `kidopia_cartoon_lora.safetensors` (cartoon LoRA)
4. Start with `start.ps1` and open http://127.0.0.1:8000.

The first photo / first drawing is slow (models are downloaded once from Hugging Face, then kept in memory).
Without a GPU everything still works: the worker makes 1 drawing of 448 px in 20 steps instead of 3 drawings of 512 px.

## Settings (optional environment variables)

| Variable | Default |
|---|---|
| `KIDOPIA_LLM_BASE_URL` | `http://127.0.0.1:11434/v1` (Ollama) |
| `KIDOPIA_SEEK_MODEL` | `phi3.5` |
| `KIDOPIA_CREATURE_MODEL` | `qwen2.5:3b` |
| `KIDOPIA_MATERIAL_MODEL` / `KIDOPIA_LORA_PATH` | files in `backend/models/` |
| `KIDOPIA_WORKER_PYTHON` | `.venv_color` python |

## Files

- `backend/app/seek_learn.py`, `backend/app/seek_lessons.py`, `backend/app/services/seek_judge.py`
- `backend/app/creature_lab.py`, `backend/app/services/creature_teacher.py`
- `backend/app/services/kidopia_llm.py` (LLM client), `kidopia_vision_client.py` + `kidopia_worker.py` (vision and drawing in `.venv_color`)
- `frontend/seek-learn.html/.js`, `frontend/creature-lab.html/.js`, `frontend/kidopia.css`
- `backend/tests/test_kidopia.py`
