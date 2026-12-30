"""Repeatable glTF materials in metres. All texels are synthesized locally."""

from functools import lru_cache
from io import BytesIO
from math import cos, hypot, pi, sin
from random import Random

import numpy as np
from PIL import Image, ImageDraw

from geometry import Surface
from material_maps import bind_maps, grain, weather

# One texture per substrate, shared across paint colours. Repeat size is in metres.
SUBSTRATES = {
    "Campus ground": ("plaza", 9.6),
    "Paving #656d6d": ("asphalt", 4),
    "Paving #c4bdab": ("pavers", 4.8),
    "Paving #bfb8a8": ("tile", 3.6),
    "Stone terrace": ("tile", 3.6),
    "Honed stair edge": ("stone", 1.8),
    "Planter masonry": ("stone", 2.6),
    "Folded perimeter trim": ("alloy", 2.4),
    "Foundation": ("stone", 3.6),
    "Entrance canopy and posts": ("stone", 4),
    "Painted exterior steel": ("steel", 2),
    "Satin aluminium": ("alloy", 1.6),
    "Roof fitting metal": ("steel", 1.6),
    "Mechanical housing": ("steel", 1.6),
    "Entrance door frame": ("alloy", 1.6),
    "Powder-coated railing": ("steel", 2.5),
    "Aluminium mullion": ("alloy", 1.6),
    "Brushed door hardware": ("alloy", 1),
    "Deck cylinders": ("alloy", 1),
    "Soffit channels": ("alloy", 2.4),
    "Ground cover": ("grass", 6),
    "Sports surfaces #597d43": ("pitch", 14),
    "Sports surfaces #9f5140": ("asphalt", 4),
    "Roof membrane": ("roof", 12),
    "Sheet metal roof": ("metal", 4),
    "Service shutter": ("metal", 4),
    "Elevation profile": ("stucco", 5),
    "Facade #": ("stucco", 6),
    "Facade accent": ("stucco", 6),
    "Slab and coping": ("stone", 4),
    "Formed gallery concrete": ("stone", 4),
    "Timber-coloured cladding": ("timber", 2.4),
    "Landscape bark": ("timber", 1.2),
    "Pond water": ("water", 7),
}


def pane_sheet():
    # Sixteen interiors shadowed at the head and jambs. These are optical
    # backing patterns for opaque glazing, not representations of actual rooms.
    y, x = (np.indices((512, 512)) + 0.5) / 128
    bay = x.astype(int) + 4 * y.astype(int)
    x, y = x % 1, y % 1
    shade = np.choose(
        bay,
        [
            0.64,
            0.83,
            0.76,
            0.92,
            0.68,
            0.88,
            0.55,
            0.77,
            0.71,
            0.58,
            0.91,
            0.61,
            0.8,
            0.66,
            0.59,
            0.82,
        ],
    )
    val = shade * (1 - 0.29 * y + 0.04 * np.cos(x * 6.28))
    # Transom shadow, rear jambs, lowered blinds, pull rails and blind folds.
    val *= np.where((x < 0.065) | (x > 0.94) | (y < 0.12), 0.76, 1)
    val *= np.where((y > 0.73) & (y < 0.77), 0.82, 1)
    # Receding ceiling and jambs, with a narrow light strip in selected bays.
    inset = np.minimum(x, 1 - x)
    ceiling = (y < 0.22) & (inset > 0.8 * y)
    val *= np.where(ceiling, 1.16, np.where(inset < 0.14, 0.79, 1))
    val += np.where(
        ceiling & (bay % 3 != 1) & (abs(y - 0.165) < 0.012) & (inset > 0.28), 0.22, 0
    )
    val *= np.where((bay % 3 == 2) & (abs(x - 0.68) < 0.017) & (y > 0.22), 0.62, 1)
    stop = np.choose(
        bay, [0, 0.36, 0, 0, 0.72, 0, 0, 0.25, 0, 0.88, 0.54, 0, 0, 0.24, 0, 0]
    )
    val = np.where(
        (y < stop) & (x > 0.04) & (x < 0.96),
        0.89 + 0.032 * np.sin(2 * pi * y * 35) - 0.12 * (stop - y < 0.023),
        val,
    )
    val *= 0.62 + 0.38 * np.clip(np.minimum.reduce([x, 1 - x, y, 1 - y]) * 22, 0, 1)
    # Recessed blinds break up the reflection behind the outer sheet.
    drape = ((bay % 4 == 0) | (bay == 7)) & (x > 0.12) & (x < 0.88) & (y > 0.16)
    pleats = np.cos(2 * np.pi * x * 12)
    val = np.where(drape, 0.66 + 0.09 * pleats - 0.08 * y, val)
    jamb = (x > 0.09) & (x < 0.91) & (y > 0.12) & (y < 0.93)
    return val * np.where(jamb, 1, 0.84)


def leaf_spray():
    # A branched, alpha-tested spray. The mask cuts out real gaps between leaflets.
    rng = Random(422)
    image = Image.new("RGBA", (512, 512), (128, 164, 77, 0))
    d = ImageDraw.Draw(image)

    def shoot(x, y, angle, length, level):
        end = (x + cos(angle) * length, y + sin(angle) * length)
        d.line([(x, y), end], fill=(101, 91, 47, 255), width=level + 1)
        for i in range(1, 8):
            a = angle + (-1) ** i * rng.uniform(0.42, 1.1)
            t = i / 8
            px = x + t * (end[0] - x)
            py = y + t * (end[1] - y)
            if level:
                shoot(px, py, a, length * rng.uniform(0.29, 0.48), level - 1)
            else:
                size = rng.uniform(13, 30)
                v = rng.uniform(0.58, 1)
                pts = [
                    (
                        px + size * (p * cos(a) - q * sin(a)),
                        py + size * (p * sin(a) + q * cos(a)),
                    )
                    for p, q in [
                        (0, 0),
                        (0.32, 0.23),
                        (0.69, 0.19),
                        (1, 0),
                        (0.64, -0.22),
                        (0.28, -0.2),
                    ]
                ]
                d.polygon(pts, fill=(int(154 * v), int(184 * v), int(86 * v), 255))
                d.polygon(
                    [pts[i] for i in (0, 1, 2, 3)],
                    fill=(int(177 * v), int(203 * v), int(103 * v), 255),
                )

    for angle in (-1.91, -1.54, -1.22):
        shoot(256, 506, angle, rng.uniform(315, 375), 2)
    return image


@lru_cache(None)
def tile(kind):
    if kind == "leaf":
        image = leaf_spray()
    else:
        n = 512 if kind in ("plaza", "pavers", "glass", "roof") else 256
        y, x = (np.indices((n, n)) + 0.5) / n
        rng = np.random.default_rng(618)

        def noise(w, h=None):
            return grain(rng, n, w, h or w)

        v = 0.92 + 0.032 * noise(5) + 0.021 * noise(19) + 0.03 * noise(n)
        if kind in ("plaza", "pavers", "roof", "tile"):
            nx, ny = {
                "plaza": (8, 8),
                "pavers": (8, 12),
                "roof": (6, 3),
                "tile": (6, 6),
            }[kind]
            u = x * nx + (0.5 * ((y * ny).astype(int) % 2) if kind == "pavers" else 0)
            v += rng.uniform(-0.05, 0.045, (ny, nx))[
                (y * ny).astype(int), u.astype(int) % nx
            ]
            grout = np.minimum(
                abs((u + 0.5) % 1 - 0.5) / nx, abs((y * ny + 0.5) % 1 - 0.5) / ny
            )
            v *= 1 - 0.29 * np.clip((0.0028 - grout) * 550, 0, 1)
            if kind == "roof":
                v -= 0.13 * np.maximum(0, noise(12, 3))
                v -= 0.085 * np.clip(noise(9, 7) + 0.3 * noise(28), 0, 1)
        elif kind == "glass":
            v = pane_sheet()
        elif kind == "stucco":
            v += 0.038 * noise(95, 5) + 0.018 * noise(186, 19)
            v += weather(rng, n)
        elif kind == "stone":
            v += 0.8 * weather(rng, n) + 0.03 * noise(21, 46)
            v -= 0.045 * (np.abs((x * 4) % 1 - 0.5) < 0.019)
        elif kind in ("alloy", "steel"):
            v = (
                0.955
                + 0.016 * noise(5, 188)
                + 0.014 * noise(8, 4)
                + 0.24 * weather(rng, n)
            )
        elif kind in ("grass", "pitch"):
            v += 0.14 * noise(113) + 0.097 * noise(23) + 0.07 * noise(7)
            if kind == "pitch":
                v -= 0.09 * (x < 0.5)
        elif kind == "asphalt":
            v += 0.11 * noise(172) + 0.037 * noise(29)
        elif kind == "timber":
            v += 0.11 * noise(90, 4) + 0.06 * noise(34, 2)
        elif kind == "metal":
            v += 0.06 * np.cos(2 * pi * 32 * y)
        elif kind == "water":
            v += 0.10 * noise(33, 95) + 0.06 * noise(8, 22)
        image = Image.fromarray(np.clip(np.rint(v * 255), 0, 255).astype("uint8"))
    stream = BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def glazing(surface):
    """Give adjacent panes independent UV islands, stable in both model variants."""
    result = Surface()
    uv = []
    if len(surface.indices) % 6:
        raise ValueError("Glazing must consist of quads")
    for i in range(0, len(surface.indices), 6):
        a, b, c, d, e, f = surface.indices[i : i + 6]
        if (a, c) != (d, e):
            raise ValueError("Unexpected pane winding")
        points = [surface.positions[j] for j in (a, b, c, f)]
        x, y, z = points[0]
        # Close neighbours share some blind settings while floors vary.
        k = (round(x * 4.7) + round(z * 3.7) + round(y * 7.4)) % 16
        if y < 1 or hypot(points[2][0] - x, points[2][2] - z) > 4:
            k = 3
        j = len(uv)
        result.positions.extend(points)
        result.normals.extend(surface.normals[q] for q in (a, b, c, f))
        result.indices.extend([j, j + 1, j + 2, j, j + 2, j + 3])
        uv.extend(
            ((k % 4 + u) / 4, (k // 4 + v) / 4)
            for u, v in ((0.01, 0.99), (0.99, 0.99), (0.99, 0.01), (0.01, 0.01))
        )
    return result, uv


def finish(glb, surface, material):
    definition = glb.doc["materials"][material]
    name = definition["name"]
    if name.startswith("Glazing #"):
        kind = "glass"
        surface, uv = glazing(surface)
    else:
        match = next((v for key, v in SUBSTRATES.items() if name.startswith(key)), None)
        if not match:
            return surface, None
        kind, scale = match
        uv = []
        for (x, y, z), (a, b, c) in zip(
            surface.positions, surface.normals, strict=True
        ):
            if abs(b) > 0.7:
                uv.append((x / scale, z / scale))
            else:
                uv.append(((x * c - z * a) / scale, -y / scale))
    glb.texture(material, kind, tile(kind))
    bind_maps(glb, material, kind)
    return surface, uv
