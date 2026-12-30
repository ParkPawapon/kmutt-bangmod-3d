"""Rooftop profiles visible in the Bangmod aerials. Local offsets in metres, estimated."""

from itertools import pairwise
from math import cos, pi, sin

from shapely.geometry import Point, box

from construction import service_bank
from exterior_features import tube
from wall import Wall


def pitched_cap(s, x, y, width, depth, h, rise, finish, hip=0):
    """A four-plane cap over a low curb. A zero hip leaves two vertical gables."""
    top = h + rise
    a, b, c, d = [
        (u, h, -v)
        for u, v in ((x, y), (x + width, y), (x + width, y + depth), (x, y + depth))
    ]
    left = (x + hip, top, -y - depth / 2)
    r = (x + width - hip, top, -y - depth / 2)
    for u, v, p, q in ((a, b, r, left), (c, d, left, r)):
        Wall.profiled_quad(s[finish], u, v, p, q)
    for u, v, p in ((b, c, r), (d, a, left)):
        dx, dy, dz = v[0] - u[0], v[1] - u[1], v[2] - u[2]
        ex, ey, ez = p[0] - u[0], p[1] - u[1], p[2] - u[2]
        normal = (dy * ez - dz * ey, dz * ex - dx * ez, dx * ey - dy * ex)
        length = sum(t * t for t in normal) ** 0.5
        s[finish].triangle((u, v, p), tuple(t / length for t in normal))
    tube(s["lip"], [left, r], 0.082)


def terrace_vessels(x, y, h, s, solid):
    """Two raised metal cylinders and exposed pipe runs seen from tour 24.

    The stand, bands and pipe terminations are an approximation. The photograph
    does not establish what the vessels contain or where the lines lead.
    """
    for north in (y - 0.45, y + 0.45):
        axis = Point(x + 7.4, north)
        body = axis.buffer(0.31, quad_segs=7)
        solid(s["tank"], body, h + 0.49, h + 1.59)
        solid(s["tank"], axis.buffer(0.25, quad_segs=7), h + 1.59, h + 1.64)
        solid(s["tank"], axis.buffer(0.11, quad_segs=6), h + 1.64, h + 1.69)
        for z in (0.45, 0.62, 1.40, 1.56):
            solid(s["roof-bar"], axis.buffer(0.325, quad_segs=7), h + z, h + z + 0.035)
        for de in (-0.19, 0.19):
            for dn in (-0.19, 0.19):
                e, n = axis.x + de, north + dn
                solid(
                    s["roof-bar"],
                    box(e - 0.026, n - 0.026, e + 0.026, n + 0.026),
                    h,
                    h + 0.45,
                )
        tube(
            s["supply"], [(axis.x, h + 0.17, -north), (axis.x, h + 0.49, -north)], 0.035
        )
        tube(
            s["supply"],
            [(axis.x - 0.03, h + 0.17, -north), (x + 8.18, h + 0.17, -north)],
            0.032,
        )
    for r, z, role in ((8.17, 0.17, "supply"), (8.30, 0.35, "tank")):
        arc = [
            (x + r * cos(i * pi / 90), h + z, -y - r * sin(i * pi / 90))
            for i in range(-36, 37)
        ]
        tube(s[role], arc, 0.037)
        for e, _, south in (arc[0], arc[-1]):
            tube(s[role], [(e, h, south), (e, h + z, south)], 0.038)


def energy_deck(outline, h, s, solid):
    """S9, tour 24. Two tilted rows on the round research terrace."""
    x, y = outline.centroid.coords[0]
    terrace_vessels(x, y, h, s, solid)
    curb = outline.buffer(-0.065)
    solid(s["trim"], curb.difference(curb.buffer(-0.16)), h, h + 1.05)
    lip = outline.buffer(-0.04)
    solid(s["trim"], lip.difference(lip.buffer(-0.21)), h + 1.05, h + 1.11)

    # The roof photograph shows five modules across, two deep. Orientation
    # within the plan, tilt and the offset of the access shelter are estimates.
    def level(north):
        return h + 0.39 + (north - y + 1.96) * 0.285

    def panel(surface, west, south, east, north, dz):
        Wall.profiled_quad(
            s[surface],
            (west, level(south) + dz, -south),
            (east, level(south) + dz, -south),
            (east, level(north) + dz, -north),
            (west, level(north) + dz, -north),
        )

    if not outline.buffer(-0.6).covers(box(x - 3.1, y - 2, x + 3.1, y + 5.71)):
        raise ValueError("S9 research deck leaves the circular roof")
    for col in range(5):
        left = x - 2.71 + col * 1.09
        for row in range(2):
            south = y - 1.96 + row * 1.98
            panel("roof-bar", left, south, left + 1.07, south + 1.96, 0)
            panel(
                "solar", left + 0.032, south + 0.032, left + 1.038, south + 1.928, 0.012
            )
            for i in range(1, 6):
                seam = left + 0.032 + i * 1.006 / 6
                panel(
                    "solar-grid",
                    seam - 0.007,
                    south + 0.033,
                    seam + 0.007,
                    south + 1.927,
                    0.021,
                )
            for i in range(1, 10):
                seam = south + 0.032 + i * 1.896 / 10
                panel(
                    "solar-grid",
                    left + 0.033,
                    seam - 0.007,
                    left + 1.037,
                    seam + 0.007,
                    0.024,
                )
        for n in (y - 1.71, y + 0.11, y + 1.7):
            solid(
                s["roof-bar"],
                box(left + 0.48, n - 0.05, left + 0.58, n + 0.05),
                h,
                level(n),
            )
    for e in (x - 1.61, x + 1.61):
        for n in (y + 3.75, y + 5.38):
            solid(s["trim"], box(e - 0.09, n - 0.09, e + 0.09, n + 0.09), h, h + 2.35)
    solid(s["trim"], box(x - 1.96, y + 3.48, x + 1.96, y + 5.7), h + 2.35, h + 2.51)
    solid(s["metal"], box(x - 1.97, y + 3.47, x + 1.97, y + 5.71), h + 2.51, h + 2.565)


def crown(s, h, solid):
    # The gold lattice sits on a raised white drum. The open ribs matter in silhouette.
    x, y = 123.7, 48.2
    drum = Point(x, y)
    solid(s["trim"], drum.buffer(5.2, quad_segs=8), h, h + 1.88)
    solid(s["frame"], drum.buffer(4.92, quad_segs=8), h + 1.88, h + 2.05)

    def ring(rise, radius, i):
        angle = 2 * pi * i / 16
        return x + radius * cos(angle), h + rise, -y + radius * sin(angle)

    levels = [(2.05, 4.85), (3.6, 3.42), (4.93, 1.78), (5.28, 0.7)]
    for z, r in levels:
        for i in range(16):
            tube(s["gilt"], [ring(z, r, i), ring(z, r, i + 1)], 0.098)
    for i in range(16):
        tube(s["gilt"], [ring(z, r, i) for z, r in levels], 0.114)
        for (a, r), (b, t) in pairwise(levels):
            tube(s["gilt"], [ring(a, r, i), ring(b, t, i + 1)], 0.052)
    solid(s["gilt"], drum.buffer(0.79), h + 5.23, h + 5.48)
    tube(s["gilt"], [(x, h + 5.4, -y), (x, h + 6.37, -y)], 0.088)
    for e in (120.9, 126.35):
        center = Point(e, 36.3)
        solid(s["trim"], center.buffer(2.23, quad_segs=6), h, h + 1.63)
        solid(s["frame"], center.buffer(1.85, quad_segs=6), h + 1.63, h + 1.69)
        solid(s["metal"], center.buffer(0.44), h + 1.69, h + 1.83)
        for i in range(6):
            a = i * pi / 6
            tube(
                s["metal"],
                [(e + r * cos(a), h + 1.71, -36.3 + r * sin(a)) for r in (-1.9, 1.9)],
                0.04,
            )


def terrace(outline, tower, h, s, solid):
    """LX. Split the exposed podium into beds, a paved margin and railings."""
    deck = outline.buffer(-1.1, join_style="mitre").difference(tower.buffer(1.2))
    for garden in (box(0, 25, 53, 50), box(-22, 53, 1, 78)):
        seed = deck.intersection(garden).buffer(-1.48, quad_segs=3)
        for bed in getattr(seed, "geoms", [seed]):
            if bed.is_empty or bed.area < 18:
                continue
            solid(s["trim"], bed.buffer(0.19, quad_segs=3), h + 0.01, h + 0.36)
            solid(s["turf"], bed, h + 0.36, h + 0.46)
            border = bed.difference(bed.buffer(-0.72, quad_segs=3))
            solid(s["hedge"], border, h + 0.46, h + 0.81)
    for a, b in pairwise(outline.exterior.coords):
        edge = Wall(a, b)
        if edge.length < 6 or not deck.covers(
            edge.band(1.4, edge.length - 1.4, -1.36, -1.15)
        ):
            continue
        count = round((edge.length - 2.8) / 1.7)
        for j in range(count + 1):
            x = 1.4 + (edge.length - 2.8) * j / count
            edge.bar(s["frame"], x - 0.027, x + 0.027, h, h + 1.26, -1.29, -1.21)
        for y in (0.96, 1.24):
            edge.bar(
                s["metal"], 1.34, edge.length - 1.34, h + y, h + y + 0.045, -1.31, -1.19
            )


def roof_profile(key, outline, h, s, solid):
    """Returns True where the roof study replaces the illustrative service bank."""
    if key == "N2":
        crown(s, h, solid)
    elif key == "N4":
        center = Point(75, 107)
        for z0, z1, r, finish in (
            (0, 0.42, 4.7, "trim"),
            (0.42, 3.00, 4.38, "wall"),
            (3, 3.22, 4.56, "trim"),
            (3.22, 3.31, 4.34, "turf"),
        ):
            solid(s[finish], center.buffer(r, quad_segs=9), h + z0, h + z1)
        for j in range(16):
            a = j * pi / 8
            x, y = center.x + 4.35 * cos(a), center.y + 4.35 * sin(a)
            solid(s["trim"], Point(x, y).buffer(0.09, quad_segs=2), h + 0.42, h + 3.0)
    elif key == "N15":
        for x, y in ((-84, 35), (-68, 56.5)):
            pad = box(x, y, x + 38, y + 10.4)
            if not outline.covers(pad):
                raise ValueError("N15 roof wing outside footprint")
            solid(s["trim"], pad, h, h + 0.8)
            pitched_cap(s, x, y, 38, 10.4, h + 0.8, 1.82, "standing", 5.15)
            for i in range(5, 34):
                for dy in (-5.16, 5.16):
                    tube(
                        s["lip"],
                        [(x + i, h + 2.63, -y - 5.2), (x + i, h + 0.81, -y - 5.2 + dy)],
                        0.024,
                        sides=6,
                    )
    elif key == "N18":
        solid(s["trim"], box(-36, -33, 15, -15), h, h + 0.71)
        pitched_cap(s, -36, -33, 51, 18, h + 0.71, 0.68, "oxide")
        for j in range(1, 18):
            x = -36 + j * 2.84
            tube(
                s["standing"],
                [(x, h + 0.72, 33), (x, h + 1.41, 24), (x, h + 0.72, 15)],
                0.047,
                sides=6,
            )
    elif key == "N10":
        solid(s["trim"], box(-18, 154, 23, 185), h, h + 1.4)
        solid(s["sand"], box(-18.4, 153.6, 23.4, 185.4), h + 1.4, h + 1.64)
        for i in range(1, 17):
            solid(
                s["lip"],
                box(-18.35 + i * 2.44, 153.7, -18.26 + i * 2.44, 185.3),
                h + 1.64,
                h + 1.70,
            )
        for x in (3, 16):
            solid(s["trim"], box(x, 117, x + 2, 140), h, h + 1.1)
        solid(s["sea"], box(2.6, 116.6, 18.4, 140.4), h + 1.1, h + 1.27)
        for j in range(4):
            for x in (5.3, 15.6):
                c = Point(x, 120 + j * 5.6)
                solid(s["metal"], c.buffer(1.65, quad_segs=5), h + 1.27, h + 2.1)
                solid(s["frame"], c.buffer(1.29, quad_segs=5), h + 2.1, h + 2.18)
    elif key == "S2-parking":
        # Q106. Broad transverse beams over the green parking deck.
        edge = max(
            (Wall(a, b) for a, b in pairwise(outline.exterior.coords)),
            key=lambda e: e.length,
        )
        for j in range(7):
            x = 3 + j * (edge.length - 6) / 6
            if not outline.covers(edge.band(x - 0.34, x + 0.34, -29, -1.2)):
                continue
            for depth in (-28.9, -1.9):
                solid(
                    s["trim"],
                    edge.band(x - 0.28, x + 0.28, depth, depth + 0.6),
                    h,
                    h + 2.85,
                )
            solid(
                s["standing"],
                edge.band(x - 0.34, x + 0.34, -29, -1.2),
                h + 2.85,
                h + 3.49,
            )
    elif key in {
        "N17",
        "S4-8-floors",
        "S4-11-floors",
        "S11",
        "S12",
        "S13",
        "S5",
        "S6",
        "S9",
        "N20",
    }:
        # Low rectangular overruns. Keep the complete section inside the roof.
        clear = outline.buffer(-1.12)
        for edge in sorted(
            (Wall(a, b) for a, b in pairwise(outline.exterior.coords)),
            key=lambda e: -e.length,
        ):
            if edge.length < 12:
                break
            left = 1.7
            width = min(11, 0.42 * edge.length)
            if not clear.covers(edge.band(left, left + width, -7.7, -1.4)):
                continue
            top = h + (2.82 if key.startswith("S") else 1.96)
            solid(
                s["trim"],
                edge.band(left + 0.28, left + width - 0.28, -7.4, -1.68),
                h,
                top,
            )
            solid(
                s["standing"],
                edge.band(left, left + width, -7.7, -1.4),
                top,
                top + 0.22,
            )
            edge.panel(
                s["frame"],
                left + 0.7,
                left + width - 0.7,
                top - 1.21,
                top - 0.46,
                -1.667,
            )
            for j in range(5):
                edge.bar(
                    s["metal"],
                    left + 0.68,
                    left + width - 0.68,
                    top - 1.2 + j * 0.15,
                    top - 1.14 + j * 0.15,
                    -1.67,
                    -1.53,
                )
            reserved = edge.band(left, left + width, -7.7, -1.4)
            service_bank(outline, h, s, solid, reserved=reserved)
            return True
        return False
    else:
        return False
    return True
