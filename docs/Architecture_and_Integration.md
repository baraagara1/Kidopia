# Wonderly | Motion Quest
## Technical design and development guide
**Goal:** A child performs an action to advance a story mission. Each completed mission unlocks one fun educational fact. There is no repetition counting.

### 1. System architecture

```
Browser (Wonderly)
    ├─ Mission selection: GET /api/missions
    ├─ Start: POST /api/sessions
    └─ Camera clip (local server) OR clearly labeled simulated action
                    │
             FastAPI backend
                    │
          Pose extraction / tracking
                    │
       ST-GCN trained checkpoint (4 classes)
                    │
        Class prediction + confidence
                    │
    Mission validation (expected vs. predicted)
         ├─ Correct: advance exactly one mission action
         ├─ Incorrect: keep the current action
         ├─ Uncertain/no pose: ask to retry
         └─ Finish: reveal predefined factual reward
                    │
         Qwen selects encouragement
      (only action labels + validation status)
                    │
          Frontend renders updated state
```

### 2. Responsibilities

| Component | Role |
|---|---|
| Frontend | Camera preview, record a short attempt, send clip, display mission instructions and progress |
| Pose estimation | Convert video frames into tracked skeleton keypoints compatible with training |
| ST-GCN | Classify one clip into jumping, jumping_jacks, clapping, squatting |
| Mission manager | Validate the expected class, enforce confidence threshold, advance once per accepted clip |
| Qwen | Select a positive message. Does not decide whether a mission passes. |
| Mission facts | Fixed editorial JSON-like Python data, not generated at runtime |

The starter is **clip-based**, not continuous streaming. A child records an approximately three-second attempt, or uploads a short development video. After the clip is classified the backend responds. This simplifies the first integration; the recording duration is a UX assumption, not a training parameter. Change it after testing your sampling pipeline.

### 3. Start with the demo
Run the server as described in README.md, open the site, select Motion Quest, choose a mission and click Try demo. The manually selected prediction exercises the actual backend validation logic, with simulated confidence values. It is never represented as model output. Camera mode cannot use the demo endpoint.

### 4. Connect ST-GCN
**Files needed from your training notebook:** exact checkpoint, full model configuration including referenced bases, joint format/order, pose extractor, class mapping, and preprocessing/testing pipeline. Reuse your existing MMAction2 environment (Python, PyTorch, CUDA, MMEngine, MMCV/MMAction2 versions). Do not guess at the versions or reinstall the full stack blindly.

1. Copy checkpoint and matching config under backend/models, or point to them on disk.
2. Activate the environment in which your trained model actually runs. Install only the lightweight backend requirements there if compatible.
3. Configure the following in Windows PowerShell (replace example paths):

```powershell
$env:STGCN_CONFIG = "C:\path\to\trained_config.py"
$env:STGCN_CHECKPOINT = "C:\path\to\best_checkpoint.pth"
$env:STGCN_DEVICE = "cuda:0"
$env:STGCN_THRESHOLD = "0.80"
```

Use cpu if your installation and performance allow. The 0.80 threshold is an initial example to calibrate on validation clips, not a verified optimal value.

4. Implement extract_pose_sequence in backend/app/services/pose.py using the exact inference pipeline from your notebook. For the included MMAction2 inference_skeleton adapter, return a sequence of dictionaries, one per frame:

```python
pose_results = [
    {
        "keypoints": frame_keypoints,       # NumPy [persons, joints, 2]
        "keypoint_scores": frame_scores,    # NumPy [persons, joints]
    },
    # ... additional sampled frames in order
]
return pose_results, (image_height, image_width)
```

Keep consistent frame sampling, skeleton convention, person tracking, joint confidence and coordinate scale. If no usable person or too few valid frames are detected, return an empty sequence. If your original notebook uses a different inference method, replace predict_video in stgcn.py with that proven method; preserve its return contract.

5. The starter adapter loads the model only once using init_recognizer and calls inference_skeleton with the trained config. Check the correct pred_score activation and verify that the four output indices are exactly:

```
0 jumping
1 jumping_jacks
2 clapping
3 squatting
```

This order is based on your previous training script; verify against your actual training annotation mapping. If your checkpoint uses different order change CLASSES in missions.py. Keep your test-time preprocessing identical. Do not infer the label mapping from alphabetical order.

6. Test predict_video on unseen test clips before testing the frontend. Test other movements, standing still, low confidence, and partial/absent persons. A closed-set classifier can be confidently incorrect on unknown actions; threshold alone does not guarantee rejection. Consider an idle/other class or pose-motion gating after evaluation.

Official MMAction2 inference reference:
https://mmaction2.readthedocs.io/en/latest/user_guides/inference.html
https://mmaction2.readthedocs.io/zh-cn/latest/_modules/mmaction/apis/inference.html

### 5. Connect Qwen (optional until you have model hosting)
The current implementation uses an optional OpenAI-compatible chat endpoint. Run Qwen on a service supporting that interface (locally or in your development environment). Configure the URL **including /v1 if required by your service**, and its actual model ID.

```powershell
$env:QWEN_BASE_URL = "http://127.0.0.1:8001/v1"
$env:QWEN_MODEL = "YOUR_SERVED_QWEN_MODEL_ID"
# If required, configure QWEN_API_KEY privately in your shell.
```

These are example settings, not a running Qwen service. You can use a text-only Qwen model because the feedback receives action labels, not video. The adapter asks Qwen to select one of several approved responses; unrecognized outputs, timeouts or an unconfigured model use a safe local response. You can expand the editorial message sets in feedback.py. Qwen cannot change success/failure, invent reward facts, or correct detailed posture from just class labels.

For a successful action the prompt includes "Status: correct. Expected action: jumping. Detected action: jumping." For a failed one it includes "Status: retry" with both labels. No camera footage or personal information is sent to Qwen. Never put secrets in frontend code.

### 6. API contract (local)
| Route | Method | Purpose |
|---|---|---|
| /api/health | GET | Basic API health and configuration presence (not proof of loaded model) |
| /api/missions | GET | List available missions without reward facts |
| /api/sessions | POST | Start a mission with mission_id and mode (demo/model) |
| /api/sessions/{id}/demo | POST | Simulated action; demo sessions only |
| /api/sessions/{id}/attempt | POST | Multipart video under field clip; model sessions only |

Example start body:

```json
{"mission_id":"kangaroo","mode":"demo"}
```

Example simulated action body:
```json
{"action":"jumping"}
```

A correct prediction advances one step. A wrong or uncertain one keeps the same step. The response includes step_index, total_steps, status, prediction_source, feedback_source, message and fact (only on completion). Progress tracks **mission tasks**, not repetitions.

Sessions are in memory and expire after an hour. No user accounts, database, video archive, authentication, or production security are implemented. Do not expose this development server publicly.

### 7. Testing and next milestones
- [x] Existing homepage linked to Motion Quest.
- [x] Mission list, game UI, demo validation, and rewards scaffolding.
- [x] Model adapter and explicit unconfigured errors.
- [x] Qwen connector with deterministic fallback.
- [ ] Integrate the exact pose extraction and checkpoint.
- [ ] Evaluate on independent clips: accuracy, macro F1, confusion matrix, latency, unknown-action rejection.
- [ ] Tune confidence/rejection thresholds on validation data; report held-out test metrics.
- [ ] Test with short recorded video and a local Qwen endpoint.
- [ ] Add richer mission artwork and content review.
- [ ] Add continuous inference only if clip mode is successfully validated.
- [ ] Before any real child uses a public deployment, complete privacy/security review, parental consent where required, data minimization, accessibility, and content review.

### 8. Privacy and child-friendly interaction
Run locally with a grown-up present. Camera access is opt-in, audio is disabled, and the child can stop the camera. The temporary upload is removed after inference; no video is intentionally stored for training. Qwen receives only action labels and status. Avoid using real children's footage in development without appropriate consent. Prefer adult volunteers and non-identifying test data.
