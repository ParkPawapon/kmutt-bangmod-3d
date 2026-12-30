"""Deterministic, tiled surface relief and linear glTF roughness maps."""

from functools import lru_cache
from io import BytesIO
from math import hypot

import numpy as np
from PIL import Image

# Horizontal/vertical pattern spacing is set in finishes.SUBSTRATES.
# All dimensions are visual estimates. Colours and roughness are artistic choices.
RELIEF = {
    "stucco": 0.76,
    "stone": 0.60,
    "pavers": 0.91,
    "roof": 0.74,
    "metal": 0.43,
    "alloy": 0.22,
    "steel": 0.33,
    "tile": 0.72,
    "glass": 0.16,
    "plaza": 0.76,
    "asphalt": 0.61,
    "grass": 0.72,
    "water": 0.46,
    "timber": 0.38,
}


def grain(rng, size, width, height):
    """Periodic bilinear interpolation of seeded, signed noise."""
    a = rng.uniform(-1, 1, (height, width))
    x, y = np.arange(size) * width / size, np.arange(size) * height / size
    col, row = x.astype(int), y.astype(int)
    x, y = x - col, (y - row)[:, None]
    b = a[:, col] * (1 - x) + a[:, (col + 1) % width] * x
    return b[row] * (1 - y) + b[(row + 1) % height] * y


def png(values):
    pixels = np.clip(np.rint(values * 255), 0, 255).astype("uint8")
    output = BytesIO()
    Image.fromarray(pixels).save(output, format="PNG")
    return output.getvalue()


def weather(rng, n):
    # Patchy fading and narrow streaks that taper below a weathered ledge.
    band = grain(rng, n, 9, 4)
    streak = np.maximum(0, grain(rng, n, 97, 3) + 0.37 * grain(rng, n, 154, 7) - 0.32)
    y = np.arange(n)[:, None] / n
    phase = (y * 2 + 0.024 * grain(rng, n, 8, 1)) % 1
    runs = streak * np.minimum(1, phase * 32) * np.exp(-phase * 4.5)
    return 0.041 * band - 0.22 * runs - 0.041 * np.maximum(0, grain(rng, n, 12, 6))


@lru_cache(None)
def relief_maps(kind):
    n = 256
    rng = np.random.default_rng(1423)
    y, x = (np.indices((n, n)) + 0.5) / n
    fine = grain(rng, n, n, n)
    broad = grain(rng, n, 7, 7)
    age = weather(rng, n)
    graininess = 0.12 * fine + 0.20 * grain(rng, n, 41, 46)
    height = graininess
    rough = 0.89 + 0.057 * broad + 0.043 * fine
    metal = np.ones_like(x)
    if kind in ("plaza", "pavers", "tile", "roof"):
        nx, ny = {"plaza": (8, 8), "pavers": (8, 12), "tile": (6, 6), "roof": (6, 3)}[
            kind
        ]
        u = x * nx + (0.5 * ((y * ny).astype(int) % 2) if kind == "pavers" else 0)
        distance = np.minimum(
            abs((u + 0.5) % 1 - 0.5) / nx, abs((y * ny + 0.5) % 1 - 0.5) / ny
        )
        gap = 1 - np.clip((distance - 0.001) * 182, 0, 1)
        height = graininess * (0.14 if kind == "tile" else 0.42) - gap * 0.76
        rough += 0.15 * gap
    elif kind == "water":
        height = 0.34 * grain(rng, n, 17, 58) + 0.11 * grain(rng, n, 7, 86)
        rough = 0.74 + 0.12 * broad
    elif kind == "timber":
        height = 0.32 * grain(rng, n, 91, 5) + 0.04 * fine
        rough = 0.9 + 0.06 * height
    elif kind in ("asphalt", "grass"):
        height = 0.29 * fine + 0.18 * grain(rng, n, 116, 117)
        rough += 0.09 * height
    elif kind == "glass":
        height = 0.75 * grain(rng, n, 6, 5) + 0.03 * grain(rng, n, 34, 4)
        rough = 0.75 + 0.06 * broad - 0.65 * age
    elif kind in ("alloy", "steel", "metal"):
        brushed = grain(rng, n, 3, 150)
        height = 0.08 * brushed + 0.024 * fine
        if kind == "metal":
            height += 0.23 * np.cos(2 * np.pi * 32 * y)
        rough = 0.81 + 0.08 * brushed + 0.06 * broad - 0.65 * age
        metal = 0.94 + 0.035 * broad + 0.29 * age
    else:
        height += 0.46 * age
        rough -= 0.55 * age
    # V increases down the image. Differentiate at the wrapped tile boundary.
    du, dv = (
        0.5 * (np.roll(height, 1, axis) - np.roll(height, -1, axis)) for axis in (1, 0)
    )
    normal = np.stack((du, dv, np.ones_like(x)), axis=-1)
    normal /= np.sqrt(np.sum(normal**2, axis=-1, keepdims=True))
    # R is deliberately unused. Lighting and contact shadows come from the scene.
    return png(0.5 + 0.5 * normal), png(
        np.stack((np.ones_like(x), rough, metal), axis=-1)
    )


def tangent(normal):
    """Tangent for the wall/plan projection, with V pointing down a wall."""
    a, b, c = normal
    if abs(b) > 0.7:
        # Increasing X along a sloping roof while holding Z constant.
        return (1 / hypot(1, a / b), -a / b / hypot(1, a / b), 0, -1 if b > 0 else 1)
    length = hypot(a, c)
    return (c / length, 0, -a / length, -1)


def bind_maps(glb, material, kind):
    if kind not in RELIEF:
        return
    target = glb.doc["materials"][material]
    if "normalTexture" in target:
        return
    normal, mr = relief_maps(kind)
    target["normalTexture"] = {
        "index": glb.image_texture(kind + "-normal", normal),
        "scale": RELIEF[kind],
    }
    target["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {
        "index": glb.image_texture(kind + "-mr", mr)
    }
