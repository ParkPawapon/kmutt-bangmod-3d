"""Photo-informed frontage details. All runs, offsets and plantings are estimates."""

from itertools import pairwise
from math import pi, sin
from random import Random

from shapely.geometry import box

from wall import Wall


def envelope_edges(key, section, edge, s, bottom, top, air, entrance, front):
    """Fold the outer lips back into the side elevations of each free roof edge."""
    style, _, width, reach = section
    a, b = 0.11, edge.length - 0.11
    if b - a < 3.25:
        return
    # Profile depth is subordinate to the distinctive brows of each building.
    if style in {"steel", "clerestory", "lintel"}:
        lip = min(reach + 0.04, 0.29)
    elif style == "slip":
        lip = 1.015
    else:
        lip = min(0.36, reach * (0.8 if front else 0.52))
    # The high S8 lettering stands 140 mm off the east face.
    if key == "S8" and edge.normal[0] > 0.8:
        lip = 0.09
    if not air.covers(edge.band(a, b, 0.006, lip + 0.06)):
        # On attached wings, trim only the contiguous exposed portion.
        n = max(1, round(edge.length / 1.2))
        pitch = (b - a) / n
        best = run = end = 0
        for i in range(n):
            if air.covers(
                edge.band(a + i * pitch, a + (i + 1) * pitch, 0.006, lip + 0.06)
            ):
                run += 1
                if run > best:
                    best, end = run, i + 1
            else:
                run = 0
        if best * pitch < 3.25:
            return
        a, b = a + (end - best) * pitch, a + end * pitch
    # Recess and return in two different planes. Avoid the sign across the
    # leading face of the curved curtain wall and the existing vaulted roof.
    head = top - (0.52 if key in {"S14", "N9", "N13"} else 0.085)
    thickness = min(0.108, width * 0.28)
    edge.bar(s["eaves"], a, b, head - thickness, head, -0.01, lip)
    edge.bar(
        s["joint"], a, b, head - thickness - 0.046, head - thickness, 0, lip * 0.65
    )
    edge.bar(
        s["eaves"], a, b, head - thickness - 0.027, head - thickness, lip - 0.025, lip
    )
    if bottom or entrance or key in {"N9", "N13", "N16"}:
        return
    # Separate the damp-proof skirting from the rendered wall. Leave the
    # centre of the bay open wherever the first floor reaches the ground.
    for x in (a, b - min(0.82, (b - a) / 5)):
        length = min(0.82, (b - a) / 5)
        edge.bar(s["base"], x, x + length, 0.04, 0.29, 0.01, 0.075)
        edge.bar(s["joint"], x, x + length, 0.29, 0.312, 0.01, 0.046)


def shrub_strip(edge, s, a, b, y, offset, seed, *, scale=1):
    """Intersecting, two-sided leafy sprays in a planted bed."""
    rng = Random(seed)
    n = max(2, round((b - a) / (0.19 * scale)))
    for i in range(n):
        middle = a + (i + 0.5) * (b - a) / n
        h = rng.uniform(0.30, 0.62) * scale
        for side in (-1, 1):
            half = rng.uniform(0.17, 0.31) * scale
            back = offset + rng.uniform(-0.06, 0.06) * scale
            front = back + side * rng.uniform(0.08, 0.21) * scale
            # Duplicate vertices per leaf fan for a full, unshared UV island.
            surf = s["fronds"]
            start = len(surf.positions)
            pts = [
                edge.point(middle + u * half, v, d)
                for u, v, d in (
                    (-1, y, back),
                    (1, y, back),
                    (1, y + h, front),
                    (-1, y + h, front),
                )
            ]
            slant = (front - back) / h
            length = (1 + slant**2) ** 0.5
            normal = (edge.normal[0] / length, -slant / length, edge.normal[2] / length)
            surf.positions.extend(pts)
            surf.normals.extend([normal] * 4)
            surf.indices.extend(start + j for j in (0, 1, 2, 0, 2, 3))


def library_landing(edge, s, left, right, rise, depth, ground, solid):
    """N10 atlas. Three wide treads, inset landing and planted ends."""
    a, b = left - 1.84, right + 4.7
    run = 0.93
    if not ground.covers(edge.band(a, b, 0.005, run + 0.03)):
        raise ValueError("N10 steps enter the mapped walking clearance")
    if depth < 0.67:
        raise ValueError("Not enough depth at the library threshold")
    # The recessed floor of the opening itself is the landing. The outer
    # staircase must not fill the separate flight to its right.
    for i in range(3):
        low = 0.035 if not i else rise * i / 3
        high = rise * (i + 1) / 3
        front = run - i * 0.31
        solid(s["terrace"], edge.band(a, b, -0.008, front), low, high - 0.019)
        solid(s["nose"], edge.band(a, b, -0.009, front + 0.018), high - 0.019, high)
        edge.panel(s["joint"], a, b, high - 0.047, high - 0.021, front + 0.003)
    for l, r in ((a + 0.08, left + 0.98), (right - 1.14, right + 0.24)):
        solid(s["bed"], edge.band(l, r, 0.018, 0.42), rise, rise + 0.34)
        solid(
            s["nose"],
            edge.band(l - 0.036, r + 0.036, 0.01, 0.455),
            rise + 0.34,
            rise + 0.39,
        )
        shrub_strip(edge, s, l + 0.04, r - 0.04, rise + 0.382, 0.23, l, scale=1.3)


def fibo_forecourt(edge, s, ground, solid):
    """N9. A bowed low bed in front of the solid wing, clear of the lobby."""
    w = edge.length
    if not ground.covers(edge.band(0.4, w - 0.4, 0.01, 3.8)):
        raise ValueError("N9 forecourt would cross an approach")
    solid(s["terrace"], edge.band(0.4, w - 0.4, 0, 3.79), 0.026, 0.086)
    for fraction in (0.61, 0.86):
        x = w * fraction
        solid(s["bed"], edge.band(x - 0.68, x + 0.68, 1.18, 2.50), 0.086, 0.245)
    # Tangent segments avoid a stair-step silhouette when viewed from the drive.
    pts = [
        edge.point(0.69 + w * 0.395 * i / 12, 0, 1.04 + 1.64 * sin(i * pi / 12))
        for i in range(13)
    ]
    for i, (p, q) in enumerate(pairwise(pts)):
        part = Wall((p[0], -p[2]), (q[0], -q[2]))
        solid(s["bed"], part.band(0, part.length, -0.49, 0), 0.086, 0.34)
        edge_y = 0.346
        shrub_strip(part, s, 0, part.length, edge_y, -0.23, i + 40, scale=1.34)
    for i in range(1, 9):
        x = w * 0.44 + i * w * 0.055
        edge.panel(s["mullion"], x - 0.022, x + 0.022, 0.09, 2.47, 0.109)


def chemical_roofs(outline, upper, level, s, solid):
    """S15. V105 shows parallel pale sheets, a central recess and green roof."""
    deck = outline.difference(upper).buffer(-0.58)
    for i in range(3):
        x = -84.4 + i * 10.8
        sheet = box(x, -128, x + 10.63, -99).intersection(deck)
        if sheet.is_empty or sheet.area < 160:
            raise ValueError("S15 lower roof no longer fits the podium")
        h = level + 0.47 + i * 0.20
        solid(s["standing"], sheet, level, h)
        for j in range(1, 13):
            rib = box(x + 0.82 * j, -128, x + 0.82 * j + 0.06, -99).intersection(sheet)
            if not rib.is_empty:
                solid(s["lip"], rib, h, h + 0.054)
    for wing in (box(-83, -155, -77, -135), box(-72, -155, -52, -145)):
        solid(s["sea"], wing.intersection(deck), level, level + 0.38)
