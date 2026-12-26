"""Talks to the Kidopia vision worker (Seek & Learn vision + Creature Lab drawing).

The models need transformers and diffusers, which live in the .venv_color
environment (like Magic Colors). Loading them takes time, so the worker is ONE
long-lived process that keeps the models in memory: one JSON line in, one JSON
line out.
"""
import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
COLOR_PYTHON = BACKEND / ".venv_color" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


class VisionUnavailable(RuntimeError):
    """The worker cannot start or a model file is missing."""


class _Worker:
    def __init__(self):
        self.proc = None
        self.lines = queue.Queue()
        self.lock = threading.Lock()
        self.next_id = 0

    def _start(self):
        python = Path(os.getenv("KIDOPIA_WORKER_PYTHON", COLOR_PYTHON))
        if not python.is_file():
            raise VisionUnavailable("The AI environment is not installed. Run setup.ps1 first.")
        self.proc = subprocess.Popen(
            [str(python), "-m", "app.services.kidopia_worker"], cwd=BACKEND,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None,   # worker logs go to this console
            text=True, encoding="utf-8", bufsize=1, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.lines = queue.Queue()
        threading.Thread(target=self._read, args=(self.proc, self.lines), daemon=True).start()

    @staticmethod
    def _read(proc, lines):
        for line in proc.stdout:
            lines.put(line)
        lines.put(None)                                    # the process ended

    def call(self, op, timeout, **kwargs):
        with self.lock:
            if self.proc is None or self.proc.poll() is not None:
                self._start()
            self.next_id += 1
            request = {"id": self.next_id, "op": op, **kwargs}
            try:
                self.proc.stdin.write(json.dumps(request) + "\n")
                self.proc.stdin.flush()
            except OSError as e:
                self.proc = None
                raise VisionUnavailable("The AI worker stopped. Please try again.") from e
            while True:
                try:
                    line = self.lines.get(timeout=timeout)
                except queue.Empty as e:
                    self.proc.kill(); self.proc = None
                    raise VisionUnavailable("The AI took too long. Please try again.") from e
                if line is None:
                    self.proc = None
                    raise VisionUnavailable("The AI worker stopped. Look at the server console for the error.")
                try:
                    answer = json.loads(line)
                except json.JSONDecodeError:
                    continue                               # not one of our lines
                if answer.get("id") != request["id"]:
                    continue
                if answer.get("error"):
                    raise VisionUnavailable(answer["error"])
                return answer["result"]


WORKER = _Worker()


def analyze_photo(path):
    """Photo -> objects seen: [{label, det, material, material_conf, box}], image size, privacy flag.
    KIDOPIA_VISION=api (default): online vision model, fast on any laptop.
    KIDOPIA_VISION=local: our models (Faster R-CNN + CLIP + DINOv2 fine-tuned) in .venv_color."""
    if os.getenv("KIDOPIA_VISION", "api").lower() != "local":
        from app.services import kidopia_llm, kidopia_vision_api
        try:
            return kidopia_vision_api.analyze(path)
        except (kidopia_llm.LLMUnavailable, kidopia_vision_api.NoAnswer) as e:
            print(f"[kidopia-vision] online vision failed ({e}), using our local models", file=sys.stderr)
    return WORKER.call("analyze", timeout=600, image_path=str(path))


def draw_creature(prompt, traits, out_path):
    """Prompt -> best drawing saved as PNG at out_path, with its CLIP scores."""
    return WORKER.call("draw", timeout=1800, prompt=prompt, traits=list(traits), out_path=str(out_path))
