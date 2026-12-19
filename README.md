# Wonderly — Motion Quest
A local, runnable starter for the first Wonderly AI activity.

## Quick start (Windows, VS Code)
1. Extract the ZIP. Open the **Wonderly_Motion_Quest** folder in VS Code.
2. Open a terminal and run:

    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

If PowerShell blocks activation, instead use:
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

On Linux/macOS: use source .venv/bin/activate in place of the Windows activation command.

3. Open **http://127.0.0.1:8000**. Select Motion Quest, then Try demo.
4. Select the indicated action to simulate a correct ST-GCN prediction. Try a wrong movement and Uncertain to test feedback.
5. See **http://127.0.0.1:8000/docs** to explore the API.

Do not open the gameplay HTML with a file:// URL: it uses the FastAPI API. The homepage assets are bundled.
No trained weights, pose model, or Qwen service are included. Demo mode is simulated; camera mode returns an explicit configuration error until integration.

## Continue development
Read [docs/Architecture_and_Integration.md](docs/Architecture_and_Integration.md) first. It contains the complete architecture, data flow, integration points, commands, test checklist, and next steps.

## Run tests
From backend, with the virtual environment active:
    python -m unittest discover -s tests -v

## Project structure
    Wonderly_Motion_Quest/
      README.md
      docs/Architecture_and_Integration.md
      frontend/
        index.html             existing homepage with Motion Quest link
        motion-quest.html      mission selection and gameplay
        quest.css              visual style
        quest.js               camera and API requests
        *.webp                 original 3D artwork
      backend/
        requirements.txt       lightweight server dependencies
        models/README.md       put your own model files here
        app/
          main.py              endpoints, session and validation
          missions.py          mission definitions and factual rewards
          services/
            pose.py            TODO: training-compatible pose extraction
            stgcn.py           model loading and inference adapter
            feedback.py        optional Qwen + safe fallback
        tests/test_api.py      mission and inference contract tests
