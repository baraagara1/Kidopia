"""Real ST-GCN adapter. No fake AI predictions are made by this module."""
from functools import lru_cache
from pathlib import Path
import os
from app.missions import CLASSES

class ModelUnavailable(Exception):
    pass

@lru_cache(maxsize=1)
def load_recognizer():
    config = os.getenv("STGCN_CONFIG")
    checkpoint = os.getenv("STGCN_CHECKPOINT")
    if not config or not checkpoint or not Path(config).is_file() or not Path(checkpoint).is_file():
        raise ModelUnavailable("Set STGCN_CONFIG and STGCN_CHECKPOINT to your training artifacts.")
    try:
        from mmaction.apis import init_recognizer
    except ImportError as e:
        raise ModelUnavailable("Install the same MMAction2/PyTorch environment used for training.") from e
    return init_recognizer(config, checkpoint, device=os.getenv("STGCN_DEVICE", "cpu"))

def predict_video(path: Path) -> tuple[str | None, float]:
    """
    Return class and score; return (None, 0.0) if no usable pose exists.
    Integrate your exact pose extraction and tracking pipeline here.
    The expected MMAction2 inference_skeleton layout is described in docs.
    """
    model = load_recognizer()
    from mmaction.apis import inference_skeleton
    from .pose import extract_pose_sequence
    pose_results, img_shape = extract_pose_sequence(path)
    if not pose_results:
        return None, 0.0
    result = inference_skeleton(model, pose_results, img_shape)
    scores = result.pred_score.detach().cpu().flatten()
    print("\n===== ST-GCN PREDICTION =====", flush=True)

    for label, score in zip(CLASSES, scores):
        print(f"{label}: {float(score) * 100:.2f}%", flush=True)
    if len(scores) != len(CLASSES):
        raise ModelUnavailable("Checkpoint class count does not match the four Wonderly labels.")
    ix = int(scores.argmax().item())
    # Verify the training config produces probabilities, not raw logits.
    if not bool(((scores >= 0) & (scores <= 1)).all()) or abs(float(scores.sum()) - 1) > 0.05:
        raise ModelUnavailable("Expected normalized classification scores; verify test-time score activation.")
    return CLASSES[ix], float(scores[ix])
