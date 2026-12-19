from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image, ImageOps

import traceback

from app.services.drawing import predict_video, predict_drawing
from app.services.feedback import drawing_feedback

router = APIRouter(prefix="/api/wonderlab")

OBJECT_THRESHOLD = 0.30
COLOR_THRESHOLD = 0.50

MAX_BYTES = 15 * 1024 * 1024


# ==========================================
# WONDERLAB ADVENTURES
# ==========================================

LEVELS = [
    {
        "id": "rainbow",
        "title": "The Broken Rainbow Machine",
        "emoji": "🌈",
        "story": "Help Bibi restore the rainbow machine!",
        "tasks": [
            {
                "object": "apple",
                "color": "red",
                "reward": "Red energy crystal restored!"
            },
            {
                "object": "sun",
                "color": "yellow",
                "reward": "Yellow energy crystal restored!"
            },
            {
                "object": "butterfly",
                "color": "blue",
                "reward": "The rainbow machine is alive!"
            }
        ],
        "fact": "Rainbows appear when sunlight passes through water droplets."
    },

    {
        "id": "kitchen",
        "title": "Bunny's Magical Kitchen",
        "emoji": "🐰",
        "story": "Help Bunny prepare a magical picnic!",
        "tasks": [
            {
                "object": "banana",
                "color": "yellow",
                "reward": "A banana appears in the basket!"
            },
            {
                "object": "carrot",
                "color": "orange",
                "reward": "A carrot is added!"
            },
            {
                "object": "strawberry",
                "color": "red",
                "reward": "The magical picnic is ready!"
            }
        ],
        "fact": "Fruits and vegetables come in many colors and provide different nutrients."
    },

    {
        "id": "forest",
        "title": "The Enchanted Forest",
        "emoji": "🌳",
        "story": "Bring the magical forest back to life!",
        "tasks": [
            {
                "object": "tree",
                "color": "green",
                "reward": "A magical tree has grown!"
            },
            {
                "object": "flower",
                "color": "pink",
                "reward": "A beautiful flower has bloomed!"
            },
            {
                "object": "butterfly",
                "color": "purple",
                "reward": "The forest is alive again!"
            }
        ],
        "fact": "Plants and animals depend on each other to survive in nature."
    },

    {
        "id": "space",
        "title": "Build Your Rocket",
        "emoji": "🚀",
        "story": "Help our astronaut prepare for a space adventure!",
        "tasks": [
            {
                "object": "airplane",
                "color": "blue",
                "reward": "Flight blueprint unlocked!"
            },
            {
                "object": "star",
                "color": "yellow",
                "reward": "Navigation system activated!"
            },
            {
                "object": "moon",
                "color": "gray",
                "reward": "Destination selected. Ready for launch!"
            }
        ],
        "fact": "The Moon shines because it reflects light from the Sun."
    }
]


# ==========================================
# GET AVAILABLE LEVELS
# ==========================================

@router.get("/levels")
def get_levels():
    return LEVELS


# ==========================================
# SUPPORTED FILE TYPES
# ==========================================

EXTENSIONS = {
    "video/mp4": ".mp4",
    "video/webm": ".webm",
    "video/quicktime": ".mov",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/bmp": ".bmp"
}

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp"
}

VIDEO_EXTENSIONS = {
    ".mp4",
    ".webm",
    ".mov"
}


# ==========================================
# CHECK THE CHILD'S DRAWING
# ==========================================

@router.post("/attempt")
def check_drawing(
    level_id: str = Form(...),
    task_index: int = Form(...),
    clip: UploadFile = File(...)
):

    try:

        # Find the selected level
        level = next(
            (item for item in LEVELS if item["id"] == level_id),
            None
        )

        if level is None:
            raise HTTPException(404, "Level not found")

        if not 0 <= task_index < len(level["tasks"]):
            raise HTTPException(400, "Invalid task")

        task = level["tasks"][task_index]

        expected_object = task["object"]
        expected_color = task["color"]

        # Detect the uploaded file type
        content_type = (
            clip.content_type or ""
        ).split(";")[0].strip().lower()

        suffix = EXTENSIONS.get(content_type)

        if suffix is None:

            suffix = Path(
                clip.filename or ""
            ).suffix.lower()

        if suffix not in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:

            raise HTTPException(
                415,
                "Unsupported image or video type"
            )

        print("\n===== WONDERLAB ATTEMPT =====")
        print("Expected object:", expected_object)
        print("Expected color:", expected_color)
        print("File type:", content_type)

        # Save uploaded file temporarily
        with TemporaryDirectory() as directory:

            file_path = Path(directory) / ("drawing" + suffix)

            size = 0

            with file_path.open("wb") as file:

                while chunk := clip.file.read(1024 * 1024):

                    size += len(chunk)

                    if size > MAX_BYTES:

                        raise HTTPException(
                            413,
                            "File too large"
                        )

                    file.write(chunk)

            if size == 0:

                raise HTTPException(
                    400,
                    "Empty file"
                )

            # ==================================
            # IMAGE INPUT
            # ==================================

            if suffix in IMAGE_EXTENSIONS:

                print("Processing image...")

                with Image.open(file_path) as image:

                    image = ImageOps.exif_transpose(image)
                    image = image.convert("RGB")

                    result = predict_drawing(image)

            # ==================================
            # VIDEO INPUT
            # ==================================

            else:

                print("Processing video...")

                result = predict_video(file_path)

        # ======================================
        # EXTRACT MODEL PREDICTIONS
        # ======================================

        detected_object = result["object"]
        detected_color = result["color"]

        object_confidence = float(
            result["object_confidence"]
        )

        color_confidence = float(
            result["color_confidence"]
        )

        object_correct = detected_object == expected_object

        color_correct = detected_color == expected_color

        print("Detected object:", detected_object)
        print("Detected color:", detected_color)

        print(
            "Object confidence:",
            f"{object_confidence:.2%}"
        )

        print(
            "Color confidence:",
            f"{color_confidence:.2%}"
        )

        # ======================================
        # VALIDATE THE DRAWING
        # ======================================

        if (
            object_confidence < OBJECT_THRESHOLD
            or color_confidence < COLOR_THRESHOLD
        ):

            status = "uncertain"

            message = (
                "I couldn't recognize your drawing clearly. "
                "Let's try again!"
            )

        elif object_correct and color_correct:

            status = "correct"

            message = "Amazing work, little artist!"

        elif object_correct:

            status = "wrong_color"

            message = (
                "You drew the correct object! "
                "Try again with the color."
            )

        elif color_correct:

            status = "wrong_object"

            message = (
                "You chose the correct color! "
                "Try again with the object."
            )

        else:

            status = "retry"

            message = (
                "Nice try, little artist! "
                "Let's read the challenge and try again."
            )

        # ======================================
        # LEVEL REWARD
        # ======================================
        characters = {
           "rainbow": "Bibi",
           "kitchen": "Bunny",
           "forest": "Foxy",
           "space": "Wondi"
           }

        message, feedback_source = drawing_feedback(
        status=status,
        expected_object=expected_object,
        expected_color=expected_color,
        detected_object=detected_object,
        detected_color=detected_color,
        character=characters.get(level_id, "Bibi")
        )

        print("Feedback source:", feedback_source)

        last_task = (
            task_index == len(level["tasks"]) - 1
        )

        print("Validation result:", status)

        return {
            "status": status,
            "message": message,
            "prediction": result,
            "expected": task,

            "reward": (
                task["reward"]
                if status == "correct"
                else None
            ),

            "fact": (
                level["fact"]
                if status == "correct" and last_task
                else None
            ),

            "final_task": (
                status == "correct" and last_task
            )
        }

    # ======================================
    # ERROR HANDLING
    # ======================================

    except HTTPException:
        raise

    except (ValueError, OSError, Image.DecompressionBombError):

        traceback.print_exc()

        raise HTTPException(
            status_code=422,
            detail="Could not process the drawing. Try another file."
        )

    except Exception:

        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="WonderLab prediction failed. Check the backend terminal."
        )

    finally:

        clip.file.close()