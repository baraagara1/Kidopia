import argparse
import gc
import random
import uuid
import numpy as np
from pathlib import Path

import torch
from PIL import Image

from app.services.openai_coloring import generate_prompts
from app.services.coloring import colorize


BACKEND = Path(__file__).resolve().parents[2]
RESULTS_DIR = BACKEND / "coloring_results"


def generate_option(image, prompt, version):

    # Retry if the safety checker rejects an image
    for seed in [123, 456, 789]:

        try:
            return colorize(
                image=image,
                prompt=prompt,
                version=version,
                seed=seed
            )

        except RuntimeError as error:

            if "rejected by safety check" not in str(error):
                raise

            print(f"Generation rejected. Retrying {version}...")

        finally:
            gc.collect()
            torch.cuda.empty_cache()

    raise RuntimeError(
        f"Unable to generate a safe image using {version}"
    )

def modify_wrong_colors(image):

    hsv = np.array(image.convert("HSV"))

    hue = hsv[:, :, 0].copy()
    saturation = hsv[:, :, 1]
    brightness = hsv[:, :, 2]

    colored_pixels = (
        (saturation > 65) &
        (brightness > 45)
    )

    # Green pixels -> purple
    green_mask = (
        (hue >= 50) &
        (hue <= 115) &
        colored_pixels
    )

    # Yellow pixels -> blue
    yellow_mask = (
        (hue >= 25) &
        (hue <= 48) &
        colored_pixels
    )

    hsv[green_mask, 0] = 195
    hsv[yellow_mask, 0] = 160

    # Fallback for drawings without green or yellow
    if not green_mask.any() and not yellow_mask.any():

        hsv[colored_pixels, 0] = (
            (hue[colored_pixels].astype(np.int16) + 85) % 256
        ).astype(np.uint8)

    return Image.fromarray(hsv, mode="HSV").convert("RGB")
def generate_quiz(image):

    print("\n===== STEP 1: GENERATING PROMPTS =====")

    prompts = generate_prompts(image)

    gc.collect()
    torch.cuda.empty_cache()

    print("Correct prompt:", prompts["correct_prompt"])
    print("Wrong prompt:", prompts["wrong_prompt"])

    print("\n===== STEP 2: CORRECT COLORING =====")

    correct_image = generate_option(
        image,
        prompts["correct_prompt"],
        version="v2"
    )

    print("\n===== STEP 3: WRONG COLORING =====")

    wrong_image = generate_option(
        image,
        prompts["wrong_prompt"],
        version="v1"
    )
    wrong_image = modify_wrong_colors(wrong_image)

    quiz_id = uuid.uuid4().hex

    output_dir = RESULTS_DIR / quiz_id
    output_dir.mkdir(parents=True, exist_ok=True)

    options = [
        (correct_image, True),
        (wrong_image, False)
    ]

    random.shuffle(options)

    correct_answer = None

    for index, (generated_image, is_correct) in enumerate(options):

        label = ["A", "B"][index]

        generated_image.save(
            output_dir / f"option_{label}.png"
        )

        if is_correct:
            correct_answer = label

    print("\n===== QUIZ GENERATED =====")
    print("Quiz ID:", quiz_id)
    print("Intended correct answer:", correct_answer)
    print("Results:", output_dir)

    return {
        "quiz_id": quiz_id,
        "option_a": str(output_dir / "option_A.png"),
        "option_b": str(output_dir / "option_B.png"),
        "correct_answer": correct_answer
    }


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)

    args = parser.parse_args()

    with Image.open(args.image) as image:
        result = generate_quiz(image)

    print(result)