"""Read sticker colors from a cube photo with a Claude vision model."""
import base64
import io
import json
import os
import re

import anthropic
from PIL import Image, ImageOps

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
VALID = set("WYROGB")

RULES = (
    "Colors: W white, Y yellow, R red, O orange, G green, B blue. Orange is lighter "
    "and more yellow-ish than red; red is deeper and slightly pink. Read every sticker "
    "carefully, one by one. Reply with JSON only, no prose.")

PROMPTS = {
    "corner": (
        "This photo shows a 3x3 Rubik's Cube from a corner angle: the top face and two "
        "side faces are visible. Return a 3x3 grid for each visible face. "
        "'left' and 'right' are the two side faces: rows top-to-bottom, columns "
        "left-to-right exactly as seen in the photo. 'top' is read as if looking straight "
        "down at that face (no mirroring; any rotation is fine). " + RULES +
        ' Format: {"top":[[..],[..],[..]],"left":[[..],[..],[..]],"right":[[..],[..],[..]]}'),
    "bottom": (
        "This photo shows one face of a 3x3 Rubik's Cube seen head-on. Return its 3x3 "
        "grid, rows top-to-bottom, columns left-to-right as seen. " + RULES +
        ' Format: {"face":[[..],[..],[..]]}'),
}
KEYS = {"corner": ("top", "left", "right"), "bottom": ("face",)}


def prep_image(data: bytes) -> str:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    img.thumbnail((1280, 1280))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


def parse_reply(text: str, kind: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("The vision model returned no JSON.")
    data = json.loads(m.group(0))
    out = {}
    for key in KEYS[kind]:
        g = data.get(key)
        ok = isinstance(g, list) and len(g) == 3 and all(
            isinstance(r, list) and len(r) == 3 and all(c in VALID for c in r) for r in g)
        if not ok:
            raise ValueError(f"Could not read the '{key}' face clearly.")
        out[key] = g
    return out


def read_photo(kind: str, data: bytes) -> dict:
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=MODEL,
        max_tokens=600,
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                         "data": prep_image(data)}},
            {"type": "text", "text": PROMPTS[kind]}]}])
    return parse_reply("".join(b.text for b in msg.content if b.type == "text"), kind)
