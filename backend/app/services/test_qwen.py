import torch
from PIL import Image
from transformers import Qwen3VLForConditionalGeneration, AutoProcessor

MODEL_ID = "Qwen/Qwen3-VL-2B-Instruct"

print("Loading Qwen3-VL...")

model = Qwen3VLForConditionalGeneration.from_pretrained(
    MODEL_ID,
    dtype=torch.float16,
    device_map="auto",
    attn_implementation="sdpa"
).eval()

processor = AutoProcessor.from_pretrained(MODEL_ID)

image = Image.open(
    r"C:\Users\DELL\Pictures\Screenshots\Capture d'écran 2026-12-08 183433.png"
).convert("RGB")

image.thumbnail((512, 512))

messages = [
    {
        "role": "user",
        "content": [
            {"type": "image", "image": image},
            {
                "type": "text",
                "text": (
    "You are generating a coloring quiz for children. "
    "Identify the objects visible in the drawing. "

    "Create two short image coloring prompts. "

    "CORRECT PROMPT: Explicitly assign a realistic color "
    "to every recognized object. For example, yellow sun, "
    "green leaves, brown tree trunk, blue sky, green grass. "

    "WRONG PROMPT: Assign obviously incorrect colors "
    "to at least three naturally colored objects. "
    "For example, purple sun, blue leaves, pink tree trunk. "

    "Do not add new objects or change the drawing. "
    "Both prompts must preserve the original black outlines. "
    "Do not describe shapes instead of colors. "

    "Return only JSON containing correct_prompt "
    "and wrong_prompt. "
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

with torch.inference_mode():
    output = model.generate(
        **inputs,
        max_new_tokens=180,
        do_sample=False
    )

result = processor.decode(
    output[0][inputs.input_ids.shape[1]:],
    skip_special_tokens=True
)

print("\n===== QWEN RESULT =====")
print(result)