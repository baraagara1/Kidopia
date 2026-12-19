"""Qwen may select from approved encouragement messages; it never validates an action."""
import os
import httpx

MESSAGES = {
    "correct": ["Wonderful work, explorer!", "You did it! Let's keep exploring!", "Fantastic! On to the next adventure!"],
    "retry": ["Nice try! Let's try that movement again.", "You're learning! Take your time.", "Ready to give it another go?"],
    "uncertain": ["I couldn't see the movement clearly. Let's try again!", "Let's make sure your whole body is in view.", "Take your time and try again when you're ready."],
    "complete": ["Mission complete! You unlocked a wonder!", "Amazing exploring! Your surprise is ready!", "You did it, explorer! Enjoy your new fact!"],
}

def feedback(status: str, expected: str, detected: str | None) -> tuple[str, str]:
    choices = MESSAGES[status]
    base, model = os.getenv("QWEN_BASE_URL"), os.getenv("QWEN_MODEL")
    if base and model:
        # Optional OpenAI-compatible local/server endpoint, e.g. a compatible
        # Qwen inference service. No video, image, name, or child ID is sent.
        prompt = f"Status: {status}. Expected action: {expected}. Detected action: {detected}. Choose exactly one message:\n" + "\n".join(choices)
        try:
            headers = {}
            if (key := os.getenv("QWEN_API_KEY")):
                headers["Authorization"] = f"Bearer {key}"
            response = httpx.post(base.rstrip("/") + "/chat/completions", headers=headers,
                json={"model": model, "messages": [
                    {"role": "system", "content": "Select one provided child-friendly message verbatim. Do not add text."},
                    {"role": "user", "content": prompt}], "max_tokens": 60, "temperature": 0.2}, timeout=8)
            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"].strip()
            if answer in choices:
                return answer, "qwen"
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
            pass
    return choices[0], "fallback"
import os
import httpx


def drawing_feedback(
    status,
    expected_object,
    expected_color,
    detected_object,
    detected_color,
    character="Bibi"
):

    messages = {

        "correct": [
            f"Wonderful! You got both the {expected_object} "
            f"and its color right!",

            f"Amazing work! {character} loves your masterpiece!",

            "You remembered the object and its color. "
            "Fantastic job, little artist!"
        ],

        "wrong_color": [
            f"You drew the correct {expected_object}! "
            "Let's try the color again.",

            f"Well done recognizing the {expected_object}! "
            f"Try coloring it {expected_color}.",

            f"{character} recognized your {expected_object}! "
            "Can you try the requested color?"
        ],

        "wrong_object": [
            f"You remembered the correct color! "
            f"Now try drawing a {expected_object}.",

            "Your color is correct! "
            "Read the drawing challenge once more.",

            f"Great coloring! {character} is waiting "
            f"for your {expected_object}."
        ],

        "retry": [
            "Great effort, little artist! "
            "Let's read the challenge again.",

            f"{character} believes in you! "
            "Take your time and try again.",

            "Every artist learns by trying. "
            "You can do this!"
        ],

        "uncertain": [
            "I couldn't see your drawing clearly. "
            "Can you show it a little closer?",

            "Try showing the whole drawing in better lighting.",

            f"{character} needs a clearer look "
            "at your masterpiece!"
        ]
    }

    choices = messages[status]

    base_url = os.getenv("QWEN_BASE_URL")
    model = os.getenv("QWEN_MODEL")

    if base_url and model:

        prompt = f"""
        You are {character}, a friendly educational character
        in a children's drawing game.

        Expected object: {expected_object}
        Expected color: {expected_color}
        Predicted object: {detected_object}
        Predicted color: {detected_color}
        Validation status: {status}

        Select the most appropriate encouraging message
        from this list. Return it exactly as written.

        {chr(10).join(choices)}
        """

        try:

            headers = {}

            api_key = os.getenv("QWEN_API_KEY")

            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"

            response = httpx.post(
                base_url.rstrip("/") + "/chat/completions",

                headers=headers,

                json={
                    "model": model,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "Select one approved child-friendly "
                                "message. Do not change the validation "
                                "result or add other content."
                            )
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": 0.3,
                    "max_tokens": 100
                },

                timeout=10
            )

            response.raise_for_status()

            answer = response.json()[
                "choices"
            ][0]["message"]["content"].strip()

            if answer in choices:
                return answer, "qwen"

        except Exception as exc:

            print("Qwen feedback unavailable:", exc)

    return choices[0], "fallback"