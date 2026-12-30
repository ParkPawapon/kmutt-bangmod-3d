"""Exterior sections interpreted from the campus atlas, photography and panoramas.

Facade axes come from the local footprint. Only project details over free air.
The profile on an unseen return is a continuation, not a separate observation.
"""

from math import sin
from random import Random

from streetscape import shrub_strip

# A second plane of trim makes slab shadows and reveals readable at street height.
# Width and projection are estimates. The colours follow the photo register.
SECTIONS = {
    "N1": ("lintel", "ebece5", 0.23, 0.32),
    "N2": ("frame", "f1f0e9", 1.56, 0.62),
    "N3": ("sunbreak", "d4c7a9", 0.19, 0.44),
    "N4": ("sunbreak", "efe5cc", 0.26, 0.50),
    "N5": ("frame", "e3dfd1", 0.56, 0.47),
    "N6": ("bracket", "e8ddbd", 0.21, 0.72),
    "N7": ("frame", "e3e2db", 0.95, 0.74),
    "N8": ("steel", "44556a", 0.13, 0.19),
    "N9": ("ribbon", "e6e8e3", 0.26, 0.35),
    "N10": ("ribbon", "d6ded3", 0.33, 0.41),
    "N11": ("bracket", "d0d6d6", 0.17, 0.31),
    "N12": ("frame", "f3f0e6", 0.46, 0.39),
    "N13": ("steel", "dbd7c7", 0.21, 0.28),
    "N14": ("steel", "716b60", 0.14, 0.21),
    "N15": ("ribbon", "f3f4ec", 0.35, 0.36),
    "N16": ("slip", "f5f5ef", 0.24, 0.28),
    "N17": ("ribbon", "eceae0", 0.42, 0.54),
    "N18": ("steel", "807367", 0.16, 0.26),
    "N19": ("vertical", "494f51", 0.20, 0.55),
    "N20": ("sunbreak", "dee1d6", 0.24, 0.34),
    "S1": ("vertical", "9ca8a8", 0.13, 0.37),
    "S2-parking": ("pierced", "e6e7de", 0.15, 0.43),
    "S2-seminar": ("lintel", "ecebe5", 0.32, 0.41),
    "S3": ("blade", "d5b877", 0.29, 0.42),
    "S4-3-floors": ("arcade", "b86664", 0.57, 0.46),
    "S4-4-floors": ("arcade", "f2eee1", 0.37, 0.39),
    "S4-8-floors": ("frame", "b6434c", 1.25, 0.68),
    "S4-11-floors": ("frame", "b6434c", 1.53, 0.69),
    "S5": ("balustrade", "d7b7b7", 0.38, 0.66),
    "S6": ("balustrade", "d88e70", 0.34, 0.68),
    "S7": ("lintel", "d5623f", 0.28, 0.44),
    "S8": ("frame", "f2f2ed", 0.63, 0.51),
    "S9": ("frame", "eeefe7", 0.54, 0.56),
    "S10": ("steel", "6e7777", 0.11, 0.24),
    "S11": ("ribbon", "f1f0e6", 0.36, 0.58),
    "S12": ("ribbon", "edece7", 0.32, 0.55),
    "S13": ("ribbon", "e5e7df", 0.34, 0.52),
    "S14": ("clerestory", "d0d9d6", 0.24, 0.37),
    "S15": ("clerestory", "b16353", 0.47, 0.31),
}


def planters(edge, s, start, end, y, reach, seed):
    """Trough and a broken hedge silhouette in front of the balcony."""
    rng = Random(seed)
    pitch = (end - start) / max(1, round((end - start) / 3.85))
    for i in range(round((end - start) / pitch)):
        a = start + i * pitch
        b = a + pitch - 0.16
        edge.bar(s["trim"], a, b, y, y + 0.32, 0, reach)
        shrub_strip(edge, s, a + 0.05, b - 0.05, y + 0.34, reach + 0.055, seed + str(i))
        for j in range(4):
            x = a + 0.08 + (b - a - 0.16) * j / 4
            width = (b - a - 0.16) / 4
            top = y + rng.uniform(0.39, 0.52)
            edge.bar(
                s["hedge" if (i + j) % 3 else "canopy"],
                x,
                x + width,
                y + 0.319,
                top,
                max(0.01, reach - 0.37),
                reach + rng.uniform(0.03, 0.09),
            )
            if rng.random() < 0.63:
                edge.panel(
                    s["hedge"],
                    x,
                    x + width * 0.48,
                    y - rng.uniform(0.01, 0.11),
                    y + 0.36,
                    reach + 0.10,
                )


def profile_edge(key, edge, s, first, last, step, top, main, front, clear, bays):
    """Build the visible detail appropriate to a straight stretch of each wing."""
    length = edge.length
    style, _, width, reach = SECTIONS[key]
    start, end = 0.21, length - 0.21
    # Shared walls on S8 and N13 leave only a few exposed bays.
    if key in {"S8", "N13"} and length > 8:
        for i in range(bays):
            a, b = length * i / bays + 0.19, length * (i + 1) / bays - 0.19
            if not clear.covers(edge.band(a, b, 0.006, reach + 0.02)):
                continue
            for floor in range(1, last):
                y = floor * step
                edge.bar(s["section"], a, b, y - 0.22, y - 0.07, -0.01, reach)
                if key == "S8":
                    edge.bar(
                        s["section"], a, a + 0.18, y, y + step - 0.22, 0, reach * 0.88
                    )
                else:
                    edge.bar(
                        s["section"], a, a + 0.18, 0.15, top - 0.12, 0, reach * 0.74
                    )
        return
    if length < 6.2 or not clear.covers(edge.band(start, end, 0.004, reach + 0.13)):
        return
    section = s["section"]
    base = first * step

    def band(y, depth=reach, thickness=width):
        edge.bar(section, start, end, y - thickness, y, -0.013, depth)

    if style == "steel":
        # Short edge returns keep the roll-up doors and truss openings unobstructed.
        for x in (start, end - width):
            edge.bar(section, x, x + width, 0.14, top - 0.14, -0.01, reach)
        band(top - 0.08)
        if not front and length > 10:
            for j in range(1, max(2, round(length / 5))):
                x = length * j / max(2, round(length / 5))
                edge.bar(
                    section,
                    x - width / 2,
                    x + width / 2,
                    0.16,
                    top - width - 0.1,
                    -0.016,
                    reach * 0.58,
                )
        if key in {"N8", "N14"}:
            for x in (0.79, end - 0.84):
                edge.bar(s["lip"], x, x + 0.11, 0.17, top - 0.13, 0, 0.15)
                for y in (0.46, top * 0.52, top - 0.5):
                    edge.bar(section, x - 0.03, x + 0.14, y, y + 0.07, 0.149, 0.18)
        return
    if style == "lintel":
        band(top - 0.08)
        for j in range(1, bays):
            x = length * j / bays
            if main and 0.15 * length < x < 0.85 * length:
                continue
            edge.bar(
                section, x - 0.085, x + 0.085, 0.12, top - width, -0.009, reach * 0.66
            )
        if key == "S7":
            band(top - 0.39, reach + 0.08, 0.39)
        return
    if style == "slip":
        # LX has opaque white brows above the recessed strips. The projections
        # follow the building back to the short returns of the tower.
        for i in range(first, last):
            band((i + 1) * step - 0.49, reach, 0.16)
            if i in (2, 4, 7, 10) and length > 13 and (front or edge.normal[2] > 0.6):
                planters(
                    edge,
                    s,
                    0.61,
                    length - 0.61,
                    i * step + 0.02,
                    reach + 0.02,
                    f"{key}/{i}/{length}",
                )
        return
    if style == "frame":
        width = min(width, length * 0.095)
        for x in (start, end - width):
            edge.bar(section, x, x + width, max(base, 0.14), top - 0.04, -0.01, reach)
        band(top - 0.03, reach + 0.04, min(width * 0.6, 0.72))
        if key == "N5" and length > 13:
            for j in range(1, bays):
                x = length * j / bays
                edge.bar(
                    section,
                    x - 0.17,
                    x + 0.17,
                    step if main else 0.16,
                    top - 0.23,
                    0,
                    reach,
                )
        if key == "N2" and edge.normal[2] > 0.8 and length > 38:
            # Deep upper overlook above the long bands facing the south lawn.
            for x in (start + width, end - width - 3.1):
                edge.bar(section, x, x + 3.1, step, top, 0, 0.55)
            for i in range(2, last):
                band(i * step + 0.15, 0.64, 0.30)
                if i in (3, 5, last - 2):
                    planters(
                        edge, s, 5.1, end - 5.1, i * step + 0.19, 0.64, f"{key}{i}"
                    )
        if key.startswith("S4-") and edge.normal[2] < -0.72 and length > 13:
            for i in range(max(first, 2), last):
                planters(
                    edge,
                    s,
                    start + width,
                    end - width,
                    i * step + 0.85,
                    reach,
                    f"{key}{i}",
                )
        return
    if style == "balustrade" and length >= 18:
        # The two residence blocks use different base colours and balconies.
        for floor in range(max(first, 1), last):
            y = floor * step
            band(y + 0.75, reach, 0.46)
            for dh in (0.87, 1.13, step - 0.39):
                edge.bar(
                    s["trim"],
                    start,
                    end,
                    y + dh,
                    y + dh + 0.055,
                    reach - 0.06,
                    reach + 0.04,
                )
        for i in range(bays + 1):
            x = start + 0.05 + (end - start - 0.1) * i / bays
            edge.bar(
                s["trim"],
                x - 0.048,
                x + 0.048,
                step + 0.2,
                top - 0.1,
                -0.02,
                reach + 0.06,
            )
        for x in (start, end - 1.43):
            edge.bar(section, x, x + 1.43, step, top + 0.04, -0.02, reach + 0.09)
        return
    if style in {"arcade", "bracket"}:
        for j in range(bays + 1):
            x = start + (end - start - width) * j / bays
            edge.bar(
                section, x, x + width, step if main else 0.15, top - 0.12, -0.02, reach
            )
        band(top - 0.05, reach + 0.04, 0.31)
        return
    if style == "vertical" and (main or front):
        start = length * 0.63 if key == "N19" else start
        count = round((end - start) / (0.93 if key == "N19" else 0.66))
        for i in range(count):
            x = start + i * (end - start) / count
            edge.bar(section, x, x + width, step + 0.11, top - 0.07, 0, reach)
        return
    if style == "pierced" and length > 18:
        if abs(edge.normal[0]) > 0.68:
            for i in range(1, last):
                for j in range(1, bays * 2):
                    if (j * 5 + 3 * i) % 11 < (i - last // 3):
                        x = j * length / (bays * 2)
                        y = i * step + 0.91 + 0.45 * sin(j * 3)
                        edge.bar(s["frame"], x - 0.37, x + 0.37, y, y + 0.72, 0, 0.039)
        for i in range(bays + 1):
            x = start + i * (end - start - width) / bays
            edge.bar(section, x, x + width, step, top, -0.012, reach)
        band(top - 0.03, reach + 0.07, 0.55)
        return
    if style == "blade" and length >= 12:
        if edge.normal[2] < -0.5:
            for i in range(18):
                x = 0.08 * length + i * 0.021 * length
                edge.bar(
                    section,
                    x,
                    x + min(width, length * 0.016),
                    base + step * 0.18,
                    top - 0.1,
                    0,
                    reach,
                )
        else:
            for i in range(first, last):
                band((i + 1) * step - 0.03, reach, 0.26)
            for x in (start, end - 0.69):
                edge.bar(section, x, x + 0.69, base + 0.25, top, 0, reach)
        return
    if style == "clerestory":
        band(top - 0.11)
        for i in range(bays):
            x = length * (i + 0.5) / bays
            if main and (0.16 * length < x < 0.84 * length):
                continue
            edge.bar(
                section,
                x - width / 2,
                x + width / 2,
                step if main else base + 0.16,
                top - width - 0.18,
                -0.018,
                reach,
            )
        return
    if style == "sunbreak":
        # The heavier top fins are produced by the gallery routine.
        for i in range(first + 1, last):
            band(i * step + 0.035, reach, 0.2)
        for x in (start, end - width):
            edge.bar(section, x, x + width, base + 0.14, top - 0.1, 0, reach)
        return
    # In the aerials CB3–5 have long, shaded strips and solid stair ends.
    if length > 14 or front:
        for i in range(first + 1, last):
            band(i * step + 0.08, reach, min(0.43, width))
        band(top - 0.05, reach + 0.08, 0.29)
    else:
        for i in range(first + 1, last):
            band(i * step + 0.03, 0.12, 0.095)
    if key in {"S11", "S12", "S13"} and not front and 10 < length < 26:
        for i in range(first + 1, last):
            y = i * step
            x = length * 0.77
            edge.bar(s["frame"], x - 0.59, x + 0.59, y + 0.92, y + 2.73, 0, 0.035)
            edge.bar(section, x - 0.7, x + 0.7, y + 2.73, y + 2.84, 0, 0.41)
