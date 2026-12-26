"""Creature Lab teacher (Eya Riahi, Objective 2): an open-source LLM judges each body part.

Habitat model v2. It replaced the data models v1 (decision tree, logistic regression, MLP,
kept in the notebook for the comparison): on 26 test questions, data model 81 %,
Qwen2.5-1.5B 77 %, Qwen2.5-3B 100 %. The LLM explains the cause BEFORE deciding
(this fixed contradictions such as the zebra), and is strict: if not sure, the answer is no.
"""
import random

from app.services.kidopia_llm import CREATURE_MODEL, ask_json, yes

TEACHER = ("You are Kidopia, a kind science teacher for children aged 6 to 10. "
           "You know animal anatomy very well and how each body part helps an animal survive in its habitat (adaptation). "
           "You always tell the scientific truth, with very simple words.")

HABITATS = {   # key: (title for the child, scene for the AI and the drawing)
    "desert":    ("the SAHARA desert 🏜️", "the hot Sahara desert with sand dunes"),
    "arctic":    ("the ARCTIC ❄️", "the freezing Arctic with ice and snow"),
    "ocean":     ("the deep OCEAN 🌊", "the deep blue ocean, under water"),
    "jungle":    ("the JUNGLE 🌴", "the tropical jungle with tall trees"),
    "plains":    ("the SAVANNA 🦒", "the wide savanna plains with tall grass"),
    "forest":    ("the FOREST 🌲", "a green forest with big trees"),
    "mountains": ("the MOUNTAINS ⛰️", "high rocky mountains"),
}
PARTS = ["feet", "covering", "colour", "special"]
PART_LABEL = {"feet": "feet", "covering": "skin or fur", "colour": "colours", "special": "special body part"}
PART_WORDS = {"feet": "feet or paws", "covering": "skin, fur, feathers or scales", "colour": "colours",
              "special": "special body part (like a hump, a trunk, horns, wings or a tail)"}


def _ask(user, keys, max_tokens=300):
    return ask_json(CREATURE_MODEL, TEACHER, user, keys, max_tokens)


def scene(habitat):
    return HABITATS[habitat][1]


def understand(answer):
    """The child's word (English, French, Tunisian Derja in Latin letters) -> English animal name.
    The AI says which language it is and what it means, THEN gives the name (no dictionary)."""
    if not answer.strip():
        return None, None
    d = _ask(
        f'A child (6 to 10 years old, in Tunisia) typed the name of an animal: "{answer}".\n'
        "It can be English, French, or Tunisian Arabic (Derja) written with Latin letters, where numbers replace "
        "Arabic letters: 3 = ain, 7 = strong h, 9 = q, 5 = kh, 2 = hamza. It can also have spelling mistakes.\n"
        "Step 1: which language is it? Step 2: what does the word mean?\n"
        "Step 3: ONLY THEN give the usual English name of this animal, singular, lowercase. "
        "If it is not an animal, animal = null.\n"
        "Put the 3 keys at the top level of ONE flat JSON object.\n"
        'JSON format (keep this order): {"language": "...", "meaning": "...", "animal": "..."}', ["animal"], 120)
    if d is None:   # the AI could not answer in JSON: keep the child's word, the AI judge will decide
        return answer.strip().lower(), None
    animal = str(d["animal"] or "").strip().lower()
    if animal in ("null", "none", "", "n/a"):
        return None, None
    return animal, d.get("language")


def judge(animal, part, habitat):
    w = PART_WORDS[part]
    return _ask(
        f"Habitat: {scene(habitat)}.\n"
        f"A child is inventing a creature that must survive there. For its {w}, the child chose the {w} of a {animal}.\n"
        "Be STRICT and scientifically correct: a child will learn your answer.\n"
        f"Step 1: describe the {w} of a real {animal} and what it is used for.\n"
        "Step 2: what are the conditions of this habitat (temperature, water, ground, food, predators)?\n"
        f"Step 3: explain if the {w} of a {animal} would help a creature to survive there, and find the CAUSE.\n"
        "Step 4: ONLY AFTER the explanation, decide: helps = true only if it is really adapted; "
        "if it is not adapted, or if you are not sure, helps = false.\n"
        "JSON format (keep this order):\n"
        '{"thinking": "your steps 1 to 3 in max 3 short sentences", '
        '"explanation": "1 or 2 short sentences for a 7-year-old child that say WHY (the cause)", "helps": true or false, '
        f'"drawing": "max 6 words describing the {w} of a {animal}, for a drawing"}}', ["helps", "explanation"], 260)


def hint(part, habitat, tried):
    d = _ask(f"Habitat: {scene(habitat)}.\nA child chose the {PART_WORDS[part]} of: {', '.join(tried)}. "
             "They do not help to survive there.\nGive ONE short hint (1 sentence) that helps the child think about "
             'what this habitat needs. Do NOT name any animal.\nJSON format: {"hint": "..."}', ["hint"], 80)
    return str(d["hint"]) if d else "Think about what makes this place hard to live in!"


def solution(part, habitat, tried):
    w = PART_WORDS[part]
    return _ask(f"Habitat: {scene(habitat)}.\nName ONE real animal (not {', '.join(tried) or 'none'}) whose {w} is very well "
                "adapted to this habitat, and explain why to a 7-year-old child.\n"
                'JSON format: {"animal": "english name", "explanation": "1 or 2 short sentences", '
                f'"drawing": "max 6 words describing its {w}, for a drawing"}}', ["animal", "explanation"], 150)


def ideas(part, habitat):
    d = _ask(f"Habitat: {scene(habitat)}.\nList 4 real animals that children know, with very different "
             f"{PART_WORDS[part]}: some well adapted to this habitat and some not at all. Mix them, no explanation.\n"
             'JSON format: {"animals": ["...", "...", "...", "..."]}', ["animals"], 60)
    found = [x for x in (d or {}).get("animals", []) if isinstance(x, str)][:4]
    random.shuffle(found)
    return found


def drawing_prompt(habitat, traits):
    """Prompt for OUR Stable Diffusion 1.5 + cartoon LoRA: exactly the format used in the notebook (LoRA training)."""
    return (f"in {scene(habitat)}, a cute cartoon baby creature with {', '.join(traits)}, full body, centered, "
            "children's book illustration, big friendly eyes, smiling")


def image_description(habitat, traits):
    """Description for an image model that understands normal sentences (Gemini image)."""
    if len(traits) == len(PARTS):
        feet, covering, colour, special = traits
        parts = (f"- its special body part: {special}\n- its body: {covering}\n- its colours: {colour}\n"
                 f"- its feet: {feet}\n")
    else:
        parts = "".join(f"- {t}\n" for t in traits)
    return ("Draw a cute cartoon illustration for children aged 6 to 10.\n"
            f"It shows ONE adorable baby fantasy creature, invented by a child to live in {scene(habitat)}. "
            "It is a mix of real animals, and each of these 4 features must be clearly visible:\n"
            f"{parts}"
            "Style: kawaii children's book illustration, soft rounded shapes, bright friendly colours, big shiny eyes, "
            "happy smile, full body, centered, simple background of its habitat. "
            "Nothing scary, no sharp teeth, no realistic photo, no text.")


__all__ = ["HABITATS", "PARTS", "PART_LABEL", "understand", "judge", "hint", "solution", "ideas", "drawing_prompt", "image_description", "yes"]
