import json
import os
import subprocess
import sys
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[2]

QWEN_PYTHON = (
    BACKEND / ".venv_color" /
    ("Scripts/python.exe" if os.name == "nt" else "bin/python")
)

MODEL_ID = "Qwen/Qwen3-VL-2B-Instruct"

ACTION_NAMES = {
    "jumping": "jumping",
    "jumping_jacks": "jumping jacks",
    "clapping": "clapping hands",
    "squatting": "squatting"
}


def feedback(status, expected, detected):

    expected_name = ACTION_NAMES.get(expected, expected)

    detected_name = (
        ACTION_NAMES.get(detected, detected)
        if status != "uncertain"
        else None
    )

    data = {
        "status": status,
        "expected": expected_name,
        "detected": detected_name
    }

    try:

        result = subprocess.run(
            [
                str(QWEN_PYTHON),
                "-m",
                "app.services.motion_feedback"
            ],
            input=json.dumps(data),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={
                **os.environ,
                "PYTHONIOENCODING": "utf-8"
            },
            cwd=BACKEND,
            timeout=60,
            check=True
        )

        for line in result.stdout.splitlines():

            if line.startswith("QWEN_RESULT:"):

                message = json.loads(
                    line.removeprefix("QWEN_RESULT:")
                )

                if isinstance(message, str) and message.strip() and len(message) <= 300:

                    print("\n===== QWEN FEEDBACK =====")
                    print("Expected:", expected_name)
                    print("Detected:", detected_name)
                    print("Status:", status)
                    print("Message:", message)
                    print("=========================\n")

                    return message, "qwen"

        raise RuntimeError("No valid Qwen response")

    except Exception as exc:

        print("Qwen feedback unavailable:", exc)

        if isinstance(exc, subprocess.CalledProcessError):
            print(exc.stderr[-1500:])

    # Fallback only if Qwen fails

    if status == "correct":
        return f"Wonderful {expected_name}! Keep exploring!", "fallback"

    if status == "complete":
        return "Amazing work! Your adventure is complete!", "fallback"

    if status == "uncertain":
        return (
            "I couldn't recognize your movement yet. "
            "Keep your whole body in view and try again.",
            "fallback"
        )

    return (
        f"Great effort! Let's try {expected_name} this time.",
        "fallback"
    )


def generate_feedback(data):

    import torch

    from transformers import (
        Qwen3VLForConditionalGeneration,
        AutoProcessor
    )

    model = Qwen3VLForConditionalGeneration.from_pretrained(
        MODEL_ID,
        dtype=torch.float16,
        device_map="auto",
        attn_implementation="sdpa",
        local_files_only=True
    ).eval()

    processor = AutoProcessor.from_pretrained(
        MODEL_ID,
        local_files_only=True
    )

    prompt = f"""
You are a friendly character in Wonderly,
an educational movement game for children.

Expected movement: {data["expected"]}
Detected movement: {data["detected"]}
Validation status: {data["status"]}

Generate a short personalized message for the child.

Rules:
- If correct, congratulate the child for the specific movement.
- If complete, celebrate finishing the adventure.
- If retry, acknowledge the child's effort without
  saying that the challenge was completed.
- Explain the difference between the detected
  movement and the requested movement.
- Give one simple, gentle instruction for the requested movement.
- Never say "You did it" or celebrate task completion
  unless the status is correct or complete.
- If uncertain, ask the child to try again with
  their whole body visible.
- Never change the validation result.
- Never criticize the child's body or abilities.
- Never claim to have seen posture details.
- Do not give intense exercise instructions.
- Use friendly, simple English.
- Maximum two short sentences.
- Return only the message.
"""

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": prompt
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
            max_new_tokens=75,
            do_sample=False
        )

    result = processor.decode(
        output[0][inputs.input_ids.shape[1]:],
        skip_special_tokens=True
    ).strip()

    return result


if __name__ == "__main__":

    data = json.load(sys.stdin)

    message = generate_feedback(data)

    print("QWEN_RESULT:" + json.dumps(message))