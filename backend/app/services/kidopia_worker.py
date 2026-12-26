"""Kidopia AI worker (runs in .venv_color): Seek & Learn vision + Creature Lab drawing.

Started once by kidopia_vision_client.py, it keeps the models in memory.
Protocol: one JSON request per line on stdin, one JSON answer per line on stdout.
Nothing is sent to an external service: every model runs on this computer.

Models (Eya Riahi's objectives):
  Seek & Learn   Faster R-CNN (COCO, pre-trained) finds the objects and proposes a name
                 CLIP ViT-B/32 (zero-shot) checks the name with a vocabulary of object names
                 DINOv2 ViT-S/14 fine-tuned on MINC-2500 (ours) recognises the material
  Creature Lab   Stable Diffusion 1.5 + our cartoon LoRA v2 draws the creature
                 CLIP keeps the best of the drawings (cute, one single creature, chosen traits)
"""
import json
import os
import random
import sys
import traceback
from pathlib import Path

OUT = sys.stdout
sys.stdout = sys.stderr            # library prints go to the console, never into our answers

BACKEND = Path(__file__).resolve().parents[2]
MODELS = BACKEND / "models"
MATERIAL_PATH = Path(os.getenv("KIDOPIA_MATERIAL_MODEL", MODELS / "kidopia_material_model.pt"))
LORA_PATH = Path(os.getenv("KIDOPIA_LORA_PATH", MODELS / "kidopia_cartoon_lora.safetensors"))
SD_BASE = "stable-diffusion-v1-5/stable-diffusion-v1-5"
CLIP_ID = "openai/clip-vit-base-patch32"

DET_MIN, LABEL_MIN, MAT_MIN, CLIP_MIN = 0.50, 0.80, 0.35, 0.45
# COCO food classes: food has no material class, the AI judge uses the name
FOOD = {"banana", "apple", "orange", "sandwich", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake",
        "egg", "lemon", "tomato", "potato"}
# CLIP vocabulary: NAMES only (objects useful for the missions that COCO does not know). No property, no answer.
VOCABULARY = ["sponge", "towel", "sock", "pillow", "paper tissue", "key", "coin", "pencil", "cork", "marble", "balloon",
              "rubber duck", "lego brick", "plastic bag", "lip gloss", "leaf", "pebble", "candle", "ice cube", "glass jar",
              "egg", "lemon", "tomato", "potato", "aluminium can", "desk lamp", "fan", "headphones", "phone charger",
              "flashlight", "calculator", "light bulb", "pen", "plate", "coat", "jacket", "scarf", "sweater", "blanket",
              "glove", "wool hat", "t-shirt", "slipper", "toy", "glass bottle", "pot", "cardboard box", "newspaper", "mug"]
COMMON = ["cup", "bottle", "spoon", "book", "phone"]
NEGATIVE = ("scary, creepy, horror, dark, angry, blood, sharp teeth, realistic photo, photograph, cropped, close-up, "
            "out of frame, deformed, extra limbs, mutated, ugly, text, watermark, many animals, group of animals, pattern, "
            "repeated, tiled, collage, wallpaper, multiple characters, sticker sheet, letters, logo, signature, "
            "wooden table, wood background, frame, mockup, product photo, coaster, mat, "
            "empty landscape, scenery only, no animal, no character, landscape photography")

_cache = {}


def torch_device():
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


# ---------------------------------------------------------------- models (loaded once, on first use)
def clip_models():
    if "clip" not in _cache:
        from transformers import CLIPModel, CLIPProcessor
        dev = torch_device()
        _cache["clip"] = (CLIPModel.from_pretrained(CLIP_ID).to(dev).eval(), CLIPProcessor.from_pretrained(CLIP_ID))
    return _cache["clip"]


def clip_probs(image, texts):
    import torch
    model, proc = clip_models(); dev = torch_device()
    with torch.no_grad():
        inp = proc(text=texts, images=image.convert("RGB"), return_tensors="pt", padding=True).to(dev)
        img = model.visual_projection(model.vision_model(pixel_values=inp["pixel_values"]).pooler_output)
        txt = model.text_projection(model.text_model(input_ids=inp["input_ids"],
                                                     attention_mask=inp["attention_mask"]).pooler_output)
        img = img / img.norm(dim=-1, keepdim=True); txt = txt / txt.norm(dim=-1, keepdim=True)
        return (100 * img @ txt.T).softmax(-1)[0].float().cpu()


def detector():
    if "det" not in _cache:
        from torchvision.models.detection import fasterrcnn_resnet50_fpn_v2, FasterRCNN_ResNet50_FPN_V2_Weights
        w = FasterRCNN_ResNet50_FPN_V2_Weights.DEFAULT
        _cache["det"] = (fasterrcnn_resnet50_fpn_v2(weights=w).to(torch_device()).eval(), w.meta["categories"])
    return _cache["det"]


def log(msg):
    print(f"[Kidopia worker] {msg}", file=sys.stderr, flush=True)


# The model was trained on Colab with a newer transformers version, where the DINOv2 attention
# layers have other names (q_proj... instead of attention.query...). Same weights, other names:
RENAMES = [(".attention.q_proj.", ".attention.attention.query."), (".attention.k_proj.", ".attention.attention.key."),
           (".attention.v_proj.", ".attention.attention.value."), (".attention.o_proj.", ".attention.output.dense.")]


def match_names(saved, expected):
    out = {}
    for k, v in saved.items():
        if k not in expected:
            for a, b in RENAMES:
                for x, y in ((a, b), (b, a)):
                    if x in k and k.replace(x, y) in expected:
                        k = k.replace(x, y)
                        break
        out[k] = v
    return out


def material_model():
    if "mat" not in _cache:
        import torch, torch.nn as nn
        from torchvision import transforms as T
        from torchvision.models import mobilenet_v2
        from transformers import AutoModel, CLIPModel
        if not MATERIAL_PATH.is_file():
            raise FileNotFoundError(f"Material model missing: copy kidopia_material_model.pt into {MODELS}")
        ck = torch.load(MATERIAL_PATH, map_location="cpu")
        names = ck["names"]; n = len(names)
        IMAGENET = ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        CLIPN = ([0.4815, 0.4578, 0.4082], [0.2686, 0.2613, 0.2758])

        class MobileNetCls(nn.Module):
            norm = IMAGENET
            def __init__(self):
                super().__init__(); m = mobilenet_v2(weights=None)
                self.backbone = m.features; self.pool = nn.AdaptiveAvgPool2d(1)
                self.head = nn.Sequential(nn.Dropout(0.2), nn.Linear(1280, n))
            def forward(self, x): return self.head(self.pool(self.backbone(x)).flatten(1))

        class CLIPCls(nn.Module):
            norm = CLIPN
            def __init__(self):
                super().__init__(); c = CLIPModel.from_pretrained(CLIP_ID)
                self.backbone = nn.ModuleDict({"vision": c.vision_model, "proj": c.visual_projection})
                self.head = nn.Sequential(nn.Dropout(0.2), nn.Linear(512, n))
            def forward(self, x): return self.head(self.backbone["proj"](self.backbone["vision"](pixel_values=x).pooler_output))

        class DinoCls(nn.Module):                         # the model chosen in our comparison (87.2 %)
            norm = IMAGENET
            def __init__(self):
                super().__init__(); self.backbone = AutoModel.from_pretrained("facebook/dinov2-small")
                self.head = nn.Sequential(nn.Dropout(0.2), nn.Linear(384, n))
            def forward(self, x): return self.head(self.backbone(pixel_values=x).pooler_output)

        arch = {"MobileNetV2": MobileNetCls, "CLIP ViT-B/32": CLIPCls, "DINOv2 ViT-S/14": DinoCls}[ck["model_name"]]
        model = arch()
        state = match_names(ck["state_dict"], model.state_dict())
        missing, unexpected = model.load_state_dict(state, strict=False)
        if missing or unexpected:
            log(f"material model: {len(missing)} missing, {len(unexpected)} unexpected weights "
                f"(first: {(missing or unexpected)[:3]})")
        if any(k.startswith("head.") for k in missing):
            raise RuntimeError("The material model file does not match the code (classifier head missing).")
        model = model.to(torch_device()).eval()
        tf = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(), T.Normalize(*model.norm)])
        _cache["mat"] = (model, tf, names)
    return _cache["mat"]


# ---------------------------------------------------------------- Seek & Learn: what is it, what is it made of?
def material_probs(image):
    import torch
    model, tf, _ = material_model()
    with torch.no_grad():
        return model(tf(image.convert("RGB")).unsqueeze(0).to(torch_device())).softmax(-1)[0].float().cpu()


def vote_material(image, g):
    """Average of the whole image + its g x g pieces (plain background pieces are skipped)."""
    import numpy as np, torch
    _, _, names = material_model()
    W, H = image.size
    probs = [material_probs(image)]
    for i in range(g):
        for j in range(g):
            tile = image.crop((j * W / g, i * H / g, (j + 1) * W / g, (i + 1) * H / g))
            if np.asarray(tile.convert("L"), dtype=np.float32).std() >= 12:
                probs.append(material_probs(tile))
    p = torch.stack(probs).mean(0); k = int(p.argmax())
    return names[k], float(p[k])


def clip_name(crop, detector_label):
    cands = list(dict.fromkeys(VOCABULARY + COMMON + ([detector_label] if detector_label not in ("object", "close-up") else [])))
    p = clip_probs(crop, [f"a photo of a {c}" for c in cands]); k = int(p.argmax())
    return cands[k], float(p[k])


def is_only_a_hand(crop):
    p = clip_probs(crop, ["a hand holding an object", "an arm and a hand", "a person's face",
                          "a whole person standing", "a child's face"])
    return float(p[0] + p[1]) >= 0.5


def merge_same_object(objs, thr=0.6):
    def area(b): return max(0, b[2] - b[0]) * max(0, b[3] - b[1])
    def inter(a, b): return area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))
    def same(a, b):
        small, big = sorted([area(a["box"]), area(b["box"])])
        return inter(a["box"], b["box"]) / max(small, 1) > thr and small / max(big, 1) > 0.3
    keep = []
    for o in sorted(objs, key=lambda o: (o["label"] in ("object", "close-up"), -o["det"])):
        if not any(same(o, k) for k in keep):
            keep.append(o)
    return keep


def material_of(crop, g=3):
    m, p = vote_material(crop, g)
    return (m, p) if p >= MAT_MIN else ("unsure", p)


def analyze(image_path):
    import torch
    from PIL import Image, ImageOps
    from torchvision.transforms.functional import to_tensor
    img = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")
    img.thumbnail((1024, 1024))
    det, labels = detector()
    with torch.no_grad():
        out = det([to_tensor(img).to(torch_device())])[0]
    objs, face = [], False
    for l, s, b in zip(out["labels"], out["scores"], out["boxes"]):
        s = float(s)
        if s < DET_MIN:
            continue
        x1, y1, x2, y2 = b.tolist()
        label = labels[int(l)] if s >= LABEL_MIN else "object"
        if label == "person":                              # privacy: a hand is fine, a face is not
            if not is_only_a_hand(img.crop((x1, y1, x2, y2))):
                face = True
            continue
        dx, dy = 0.1 * (x2 - x1), 0.1 * (y2 - y1)
        crop = img.crop((x1 + dx, y1 + dy, x2 - dx, y2 - dy))
        name, p = clip_name(crop, label)                   # CLIP checks the detector's name
        if name != label and p >= CLIP_MIN:
            label, s = name, p
        mat = ("food", 1.0) if label in FOOD else material_of(crop)
        objs.append({"label": label, "det": round(s, 2), "material": mat[0], "material_conf": round(mat[1], 2),
                     "box": [round(x1), round(y1), round(x2), round(y2)]})
    if not objs and not face:                             # nothing found (e.g. hidden by the hand): whole photo
        name, p = clip_name(img, "close-up")
        label = name if p >= CLIP_MIN else "close-up"
        mat = ("food", 1.0) if label in FOOD else material_of(img, 4)
        objs.append({"label": label, "det": round(p, 2), "material": mat[0], "material_conf": round(mat[1], 2),
                     "box": [0, 0, img.width, img.height]})
    return {"objects": merge_same_object(objs), "width": img.width, "height": img.height, "person_face": face}


# ---------------------------------------------------------------- Creature Lab: draw the creature
def sd_pipeline():
    if "sd" not in _cache:
        import torch
        from diffusers import StableDiffusionPipeline
        dev = torch_device()
        sd = StableDiffusionPipeline.from_pretrained(SD_BASE, torch_dtype=torch.float16 if dev == "cuda" else torch.float32)
        sd = sd.to(dev); sd.set_progress_bar_config(disable=True)
        use_lora = LORA_PATH.is_file()
        if use_lora:
            sd.load_lora_weights(str(LORA_PATH.parent), weight_name=LORA_PATH.name)
        _cache["sd"] = (sd, use_lora)
    return _cache["sd"]


def draw(prompt, traits, out_path):
    import numpy as np, torch
    sd, use_lora = sd_pipeline()
    gpu = torch_device() == "cuda"
    n = int(os.getenv("KIDOPIA_DRAW_IMAGES", "3" if gpu else "1"))
    steps = int(os.getenv("KIDOPIA_DRAW_STEPS", "30" if gpu else "20"))
    size = int(os.getenv("KIDOPIA_DRAW_SIZE", "512" if gpu else "448"))
    full = ("kidopia style, " if use_lora else "") + "one single creature alone, " + prompt
    ok = []
    for attempt in range(int(os.getenv("KIDOPIA_DRAW_TRIES", "2"))):
        gen = torch.Generator(torch_device()).manual_seed(random.randint(0, 10_000))
        with torch.no_grad():
            imgs = sd(full, negative_prompt=NEGATIVE, num_inference_steps=steps, guidance_scale=9.0,
                      num_images_per_prompt=n, height=size, width=size, generator=gen,
                      cross_attention_kwargs={"scale": 0.7} if use_lora else None).images
        imgs = [im for im in imgs if np.array(im).max() > 10]   # black image = false alarm of the safety filter
        # CLIP checks that a creature is really there (not only the habitat)
        with_creature = [im for im in imgs
                         if float(clip_probs(im, ["a cartoon animal creature", "an empty landscape with no animal"])[0]) > 0.5]
        ok = with_creature or ok or imgs
        if with_creature:
            break
        log(f"drawing {attempt + 1}: no creature found by CLIP, drawing again")
    if not ok:
        return {"blocked": True}
    best, best_s, scores = None, -1, None
    for img in ok:                                          # CLIP keeps the best drawing
        cute = float(clip_probs(img, ["a cute friendly cartoon for young children", "a scary frightening monster"])[0])
        whole = float(clip_probs(img, ["one single full body cartoon creature, centered", "many animals in a repeated pattern"])[0])
        tr = float(np.mean([float(clip_probs(img, [f"a creature with {t}", "a creature"])[0]) for t in traits])) if traits else 0.5
        if cute + whole + tr > best_s:
            best, best_s, scores = img, cute + whole + tr, {"cute": round(cute, 2), "one_creature": round(whole, 2), "traits": round(tr, 2)}
    best.save(out_path)
    return {"blocked": False, "scores": scores, "drawings": len(ok), "lora": use_lora, "device": torch_device()}


OPS = {"analyze": lambda r: analyze(r["image_path"]),
       "draw": lambda r: draw(r["prompt"], r.get("traits", []), r["out_path"])}


def main():
    print("[Kidopia worker] ready", file=sys.stderr, flush=True)
    for line in sys.stdin:
        if not line.strip():
            continue
        req = json.loads(line)
        try:
            ans = {"id": req.get("id"), "result": OPS[req["op"]](req)}
        except FileNotFoundError as e:
            ans = {"id": req.get("id"), "error": str(e)}
        except Exception as e:                            # keep the worker alive, report the error
            traceback.print_exc()
            ans = {"id": req.get("id"), "error": f"AI error: {type(e).__name__}"}
        OUT.write(json.dumps(ans) + "\n"); OUT.flush()


if __name__ == "__main__":
    main()
