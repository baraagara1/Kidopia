from pathlib import Path
from functools import lru_cache

import torch
from torch import nn
from torchvision import models, transforms
from PIL import Image


DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "wonderlab_efficientnet_b3.pt"
)


# Same architecture as our trained model
class MultiTask(nn.Module):

    def __init__(self, num_objects, num_colors):
        super().__init__()

        self.backbone = models.efficientnet_b3(
            weights=None
        )

        dim = self.backbone.classifier[-1].in_features

        self.backbone.classifier = nn.Identity()

        self.object_head = nn.Linear(dim, num_objects)
        self.color_head = nn.Linear(dim, num_colors)

    def forward(self, x):
        features = self.backbone(x)

        return (
            self.object_head(features),
            self.color_head(features)
        )


# Same preprocessing as training
transform = transforms.Compose([
    transforms.Resize((300, 300)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])


# Load the model only once
@lru_cache(maxsize=1)
def load_model():

    checkpoint = torch.load(
        MODEL_PATH,
        map_location="cpu",
        weights_only=True
    )

    objects = checkpoint["objects"]
    colors = checkpoint["colors"]

    model = MultiTask(
        len(objects),
        len(colors)
    )

    model.load_state_dict(
        checkpoint["state_dict"],
        strict=True
    )

    model = model.to(DEVICE)
    model.eval()

    print("WonderLab model loaded!")
    print("Device:", DEVICE)
    print("Objects:", len(objects))
    print("Colors:", len(colors))

    return model, objects, colors


# Drawing prediction
@torch.inference_mode()
def predict_drawing(image):

    model, objects, colors = load_model()

    image = image.convert("RGB")

    x = transform(image).unsqueeze(0).to(DEVICE)

    object_logits, color_logits = model(x)

    object_probs = object_logits.softmax(dim=1)[0]
    color_probs = color_logits.softmax(dim=1)[0]

    object_idx = int(object_probs.argmax())
    color_idx = int(color_probs.argmax())

    result = {
        "object": objects[object_idx],
        "color": colors[color_idx],
        "object_confidence": float(
            object_probs[object_idx]
        ),
        "color_confidence": float(
            color_probs[color_idx]
        )
    }

    print("\n===== WONDERLAB PREDICTION =====")

    print("Object:", result["object"])
    print("Color:", result["color"])

    print(
        "Object confidence:",
        f"{result['object_confidence']:.2%}"
    )

    print(
        "Color confidence:",
        f"{result['color_confidence']:.2%}"
    )

    return result
import cv2


def extract_best_frame(video_path):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError("Cannot open video")

    fps = cap.get(cv2.CAP_PROP_FPS)

    # Sample approximately five frames per second
    interval = max(1, int(fps / 5))

    best_frame = None
    best_score = -1
    frame_index = 0

    try:
        while True:

            success, frame = cap.read()

            if not success:
                break

            if frame_index % interval == 0:

                gray = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2GRAY
                )

                # Estimate image sharpness
                score = cv2.Laplacian(
                    gray,
                    cv2.CV_64F
                ).var()

                if score > best_score:
                    best_score = score
                    best_frame = frame.copy()

            frame_index += 1

    finally:
        cap.release()

    if best_frame is None:
        raise ValueError("No valid frame found")

    rgb_frame = cv2.cvtColor(
        best_frame,
        cv2.COLOR_BGR2RGB
    )

    return Image.fromarray(rgb_frame)


def predict_video(video_path):

    image = extract_best_frame(video_path)

    return predict_drawing(image)
import cv2


def extract_best_frame(video_path):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        cap.release()
        raise ValueError("Cannot open video")

    best_frame = None
    best_score = -1

    try:
        while True:
            success, frame = cap.read()

            if not success:
                break

            gray = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2GRAY
            )

            score = cv2.Laplacian(
                gray,
                cv2.CV_64F
            ).var()

            if score > best_score:
                best_score = score
                best_frame = frame.copy()

    finally:
        cap.release()

    if best_frame is None:
        raise ValueError("No valid frame found")

    rgb = cv2.cvtColor(
        best_frame,
        cv2.COLOR_BGR2RGB
    )

    return Image.fromarray(rgb)


def predict_video(video_path):

    image = extract_best_frame(video_path)

    return predict_drawing(image)