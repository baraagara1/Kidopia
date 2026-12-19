import argparse
from pathlib import Path

import torch
from PIL import Image, ImageOps

from diffusers import (
    ControlNetModel,
    StableDiffusionControlNetPipeline,
    UniPCMultistepScheduler
)


BACKEND = Path(__file__).resolve().parents[2]
MODELS_DIR = BACKEND / "models"

BASE_MODEL = "stable-diffusion-v1-5/stable-diffusion-v1-5"

MODEL_PATHS = {
    "v1": MODELS_DIR / "controlnet_v1",
    "v2": MODELS_DIR / "controlnet_v2"
}

RESOLUTION = 256
SEED = 123


def load_model(version="v2"):

    if version not in MODEL_PATHS:
        raise ValueError("Choose v1 or v2")

    model_path = MODEL_PATHS[version]

    print(f"Loading ControlNet {version.upper()}...")

    controlnet = ControlNetModel.from_pretrained(
        str(model_path),
        torch_dtype=torch.float16,
        use_safetensors=True,
        local_files_only=True
    )

    pipeline = StableDiffusionControlNetPipeline.from_pretrained(
        BASE_MODEL,
        controlnet=controlnet,
        torch_dtype=torch.float16,
        use_safetensors=True
    )

    pipeline.scheduler = UniPCMultistepScheduler.from_config(
        pipeline.scheduler.config
    )

    # Reduce GPU memory usage
    pipeline.enable_model_cpu_offload()

    if pipeline.safety_checker is None:
        raise RuntimeError("Image safety checker unavailable")

    print(f"ControlNet {version.upper()} loaded successfully!")

    return pipeline


def prepare_image(image):

    image = ImageOps.exif_transpose(image)
    image = image.convert("RGBA")

    background = Image.new(
        "RGBA", image.size, "white"
    )

    background.alpha_composite(image)

    image = background.convert("RGB")

    image = ImageOps.pad(
        image,
        (RESOLUTION, RESOLUTION),
        method=Image.Resampling.LANCZOS,
        color="white"
    )

    return image


@torch.inference_mode()
def colorize(image, prompt, version="v2", seed=SEED):

    pipeline = load_model(version)
    image = prepare_image(image)

    generator = torch.Generator(
        device="cpu"
    ).manual_seed(seed)

    print("Generating colored drawing...")

    result = pipeline(
        prompt=prompt,
        negative_prompt=(
            "photorealistic, extra objects, "
            "changed outlines, blurry, text, watermark, "
            "colored background"
        ),
        image=image,
        height=RESOLUTION,
        width=RESOLUTION,
        num_inference_steps=25,
        guidance_scale=8.0,
        controlnet_conditioning_scale=1.0,
        generator=generator
    )

    flags = result.nsfw_content_detected

    if flags is None or any(flags):
        raise RuntimeError("Generated image rejected by safety check")

    print("Colorization complete!")

    return result.images[0]


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--image", required=True)
    parser.add_argument("--version", choices=["v1", "v2"], required=True)
    parser.add_argument("--prompt", required=True)

    args = parser.parse_args()

    with Image.open(args.image) as image:

        result = colorize(
            image,
            args.prompt,
            args.version
        )

    output_dir = BACKEND / "coloring_results"
    output_dir.mkdir(exist_ok=True)

    output_path = output_dir / f"result_{args.version}.png"

    result.save(output_path)

    print("Result saved to:", output_path)