import gc
import json
import torch

from PIL import Image
from transformers import (
    Qwen3VLForConditionalGeneration,
    AutoProcessor
)

MODEL_ID = "Qwen/Qwen3-VL-2B-Instruct"


@torch.inference_mode()
def generate_prompts(image):

    print("Loading Qwen3-VL...")

    model = Qwen3VLForConditionalGeneration.from_pretrained(
        MODEL_ID,
        dtype=torch.float16,
        device_map="auto",
        attn_implementation="sdpa"
    ).eval()

    try:
        processor = AutoProcessor.from_pretrained(MODEL_ID)

        image = image.convert("RGB")
        image.thumbnail((512, 512))

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {
                        "type": "text",
                        "text": (
                            "You are creating a coloring quiz for children. "
                            "Identify the objects in the drawing. "
                            "Generate two short coloring prompts. "

                            "CORRECT PROMPT: Assign realistic colors "
                            "to the recognized objects. "

                            "WRONG PROMPT: Assign obviously unrealistic "
                            "colors to natural objects, such as a green "
                            "sun, purple leaves or blue tree trunks. "

                            "Do not add objects. "
                            "Avoid contradictory color instructions. "
                            "Preserve the original outlines. "

                            "Return only JSON containing "
                            "correct_prompt and wrong_prompt. "
                            "Keep each prompt under 45 words."
                        )
                    }
                ]
            }
        ]

        inputs = processor.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=True,
            return_tensors="pt"
        ).to(model.device)

        inputs.pop("token_type_ids", None)

        output = model.generate(
            **inputs,
            max_new_tokens=220,
            do_sample=False
        )

        response = processor.decode(
            output[0][inputs.input_ids.shape[1]:],
            skip_special_tokens=True
        )

        # Extract JSON if Qwen adds Markdown formatting
        start = response.index("{")
        end = response.rindex("}") + 1

        prompts = json.loads(response[start:end])

        prefix = (
            "Simple children's coloring book illustration. "
            "Flat solid colors, black outlines. "
        )

        return {
            "correct_prompt": prefix + prompts["correct_prompt"],
            "wrong_prompt": prefix + prompts["wrong_prompt"]
        }

    finally:
        del model
        gc.collect()
        torch.cuda.empty_cache()