"""Seek & Learn judge: an open-source LLM REASONS about the object seen by the vision models.

No answer is written by hand: each condition of a mission becomes ONE simple science question,
the LLM explains the cause first, then answers. For weights, the LLM estimates the grams and
Python only compares the numbers (LLMs compare quantities badly "in their head").
Model chosen after comparing 3 LLMs on 40 test cases: Phi-3.5-mini (87.5 %).
"""
import re

from app.services.kidopia_llm import SEEK_MODEL, ask_json, yes

TEACHER = ("You are Kidopia, a kind science teacher for children aged 6 to 10. "
           "You know physics very well: materials, density, weight, heat, light, water, electricity, recycling, plants. "
           "You always tell the scientific truth, with very simple words.")

QUESTIONS = {   # questions only, no answers
    "floats":        "Does {o} float on water?",
    "air_inside":    "Is {o} full of air inside (hollow, or with a lot of air trapped inside)?",
    "natural":       "Is {o} found as it is in nature, without being made by people?",
    "conducts_heat": "Does heat travel quickly through {o} (is it a good heat conductor)?",
    "feels_cold":    "Does {o} feel cold when you touch it at room temperature?",
    "keeps_warm":    "Can {o} keep a person warm in winter (if you wear it, hug it or wrap yourself in it)?",
    "transparent":   "Can you see through {o}?",
    "shiny":         "Is {o} shiny, so that it reflects light like a mirror?",
    "round":         "Is {o} round, so that it can roll?",
    "flat":          "Does {o} have a big flat side, so that it slides instead of rolling?",
    "long":          "Is {o} long and thin?",
    "absorbs":       "Does {o} soak up water (water gets inside it)?",
    "soft":          "Is {o} soft, so that it squashes when you press it?",
    "uses_elec":     "Does {o} need electricity (a battery or a plug) to work?",
    "conducts_elec": "Can electricity flow through {o} (is it an electrical conductor)?",
    "from_trees":    "Does {o} come from a tree (made of wood or paper, or a fruit that grows on a tree)?",
    "once_alive":    "Was {o} once part of a living thing (a plant, a tree or an animal)?",
    "recyclable":    "Can {o} be put in a recycling bin (paper, glass, metal or plastic bin) to be recycled?",
    "paper_bin":     "Does {o} go in the PAPER recycling bin?",
    "compost":       "Can {o} go in the compost, because it rots and turns into soil?",
    "breakable":     "Could {o} break into pieces if it falls on the floor?",
    "bendable":      "Can you easily bend or fold {o} with your hands?",
    "food":          "Can people eat {o}?",
    "fruit":         "Is {o} a fruit for scientists (it grows from a flower and contains the seeds)?",
    "vegetable":     "Is {o} a vegetable (a root, stem, leaf or flower of a plant that we eat)?",
}
WEIGHT_PROPS = ("light", "heavy", "lighter_than", "heavier_than")
# Questions about what the OBJECT is or does: only its name is given, so the camera's material cannot mislead the AI
OBJECT_QUESTIONS = {"uses_elec", "food", "fruit", "vegetable", "compost", "round", "flat", "long", *WEIGHT_PROPS}


def a(word):
    return ("an " if word[:1].lower() in "aeiou" else "a ") + word


def known(label):
    return label not in ("object", "close-up")


def thing(label, mat):
    if known(label):
        return label
    return f"{mat} object" if mat not in (None, "unsure", "food") else "object"


def describe(label, mat):
    """What the vision saw, as text. None if there is nothing to reason about."""
    has_mat = mat not in (None, "unsure", "food")
    if not known(label):
        return f"an object made of {mat}" if has_mat else None
    return a(label) + (f" made of {mat}" if has_mat else "")


def clean(s):
    return re.sub(r"[^\w\s,.'!?-]", "", s).strip()          # removes the emoji of the mission


def _ask(user, keys, max_tokens=200):
    return ask_json(SEEK_MODEL, TEACHER, user, keys, max_tokens)


def fact_text(obj, prop):
    d = _ask(
        f"Question about {obj}, an everyday object in its usual form (a container is empty): {QUESTIONS[prop].format(o=obj)}\n"
        "The name and the material were guessed by a computer vision system from a photo (never mention it). Use BOTH: the NAME tells what the object is and what it does; "
        "the MATERIAL decides its physical properties (floating, heat, electricity, light, breaking). "
        "If they seem to disagree, think about what this kind of object really is.\n"
        "Think like a scientist and tell the truth, even if it is surprising.\n"
        "First write the explanation (the CAUSE, with simple words for a 7-year-old child, talking only about the object), THEN the answer.\n"
        "The answer MUST agree with your explanation.\n"
        'JSON format (keep this order): {"explanation": "1 or 2 short sentences", "answer": true or false}',
        ["answer", "explanation"])
    if d is None:
        return None, ""
    return yes(d["answer"]), str(d["explanation"]).strip()


def grams(obj):
    d = _ask(f"Estimate the usual weight of {obj} in grams (a typical one, found in a home or a school).\n"
             "First explain in 1 short sentence (its size and what it is made of), THEN give the number.\n"
             'JSON format (keep this order): {"explanation": "...", "grams": number}', ["grams", "explanation"], 120)
    if d is None:
        return None, ""
    txt = str(d["grams"]).replace(",", "")
    m = re.search(r"\d+(\.\d+)?", txt)
    if not m:
        return None, ""
    return float(m.group(0)) * (1000 if "kg" in txt.lower() else 1), str(d["explanation"]).strip()


def show_weight(g):
    return f"{g:.0f} g" if g < 1000 else f"{g / 1000:.1f} kg"


def fact(obj, prop):
    name, _, ref = prop.partition(":")
    if name not in WEIGHT_PROPS:
        return fact_text(obj, name)
    g, why = grams(obj)
    if g is None:
        return None, ""
    if name in ("light", "heavy"):          # mission definitions: lift with one finger (<= 300 g) / too heavy for a child (>= 2 kg)
        return (g <= 300 if name == "light" else g >= 2000), f"{why} It weighs about {show_weight(g)}."
    g_ref, _ = grams(a(ref))
    if g_ref is None:
        return None, ""
    v = g < g_ref if name == "lighter_than" else g > g_ref
    return v, f"{why} It weighs about {show_weight(g)}, and {a(ref)} about {show_weight(g_ref)}."


def check(label, mat, mission):
    """-> (True / False / None, message for the child). None = the AI cannot tell."""
    obj = describe(label, mat)
    if obj is None:
        return None, "Hmm, I can't see well what it is. Try a closer photo, with good light."
    reasons = []
    for prop, expected in mission["conds"]:
        name_only = known(label) and prop.split(":")[0] in OBJECT_QUESTIONS
        v, why = fact(a(label) if name_only else obj, prop)
        if v is None:
            return None, "Hmm, I need to think more about this one. Try another object!"
        if v != expected:
            return False, f"Your {thing(label, mat)} doesn't fit: {why}"
        reasons.append(why)
    return True, "Yes! " + " ".join(reasons)


def hint(mission, tried):
    d = _ask(f'Science mission for a child: "{clean(mission["text"])}".\n'
             + (f"The child already showed: {', '.join(tried)}. It did not fit.\n" if tried else "")
             + "Give ONE short hint (1 sentence) that helps the child think about the science "
               "(which material, which shape, what is inside...). Do NOT give the full answer.\n"
               'JSON format: {"hint": "..."}', ["hint"], 80)
    return str(d["hint"]) if d else mission["hint"]


def experiment(label, mat, expected_floats, floated):
    """The child tested the object in a bowl of water."""
    if floated == expected_floats:
        return "Your experiment confirms it: that's real science! 🔬"
    obj = describe(label, mat) or "this object"
    d = _ask(f"We expected {obj} to {'float' if expected_floats else 'sink'}, but in the child's bowl it "
             f"{'floated' if floated else 'sank'}. Give 1 or 2 short possible scientific reasons, for a 7-year-old child.\n"
             'JSON format: {"reasons": "..."}', ["reasons"], 100)
    why = d["reasons"] if d else "Maybe it is hollow, or made of another material."
    return f"Interesting! {why} Scientists always test their ideas! 🔬"
