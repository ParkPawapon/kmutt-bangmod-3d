"""Visible roof and wall sections from KMUTT's Bangmod panoramas.

Dimensions are local estimates. Each section is tied to its observed side.
"""

from itertools import pairwise
from math import ceil, dist

from shapely import LineString, orient_polygons

from exterior_features import tube
from massing import height_break
from service_roofs import face_normal
from wall import Opening, Wall

ROOF_VIEWS = {
    "N1": (
        103,
        "Red-brown hipped roof with a return along the pond. See also camera 106.",
    ),
    "S1": (103, "Two pale longitudinal covers separated by a recessed strip."),
    "S7": (
        102,
        "Pale outer roof and inset rectangular rim behind the orange eaves. The far edge is obscured.",
    ),
    "S10": (
        17,
        "Only the curved entrance edge is visible. The rest of the roof is an unverified plain cover.",
    ),
}


def n1_hip(outline, h, s, solid):
    """Fit the two ridges and shared valley to the six-corner Welcome Center."""
    seat = orient_polygons(outline.buffer(-0.62, join_style="mitre"))
    if seat.geom_type != "Polygon" or len(seat.exterior.coords) != 7:
        raise ValueError("Recheck N1 ridge layout against changed footprint")
    corners = list(seat.exterior.coords)[:-1]
    first = max(range(6), key=lambda i: dist(corners[i], corners[(i + 1) % 6]))
    # NE, NW, SW, short return, valley, long return. Keep the mapped rotation.
    a, b, c, d, e, f = corners[first:] + corners[:first]
    if not (a[0] > b[0] > c[0] - 2 and c[1] < e[1] < b[1] and d[0] < f[0]):
        raise ValueError("N1 wing orientation changed")

    def point(p, rise=0):
        return p[0], h + 0.24 + rise, -p[1]

    def midpoint(u, v):
        return tuple((x + y) / 2 for x, y in zip(u, v, strict=True))

    def toward(p, q, metres):
        fraction = metres / dist(p, q)
        return tuple(x + (y - x) * fraction for x, y in zip(p, q, strict=True))

    joint = midpoint(b, e)
    east = toward(midpoint(a, f), joint, dist(a, f) / 2)
    south = toward(midpoint(c, d), joint, dist(c, d) / 2)
    if not seat.covers(LineString([east, joint, south])):
        raise ValueError("N1 ridge outside the roof seat")
    solid(s["trim"], seat, h, h + 0.24)
    j, r, t = (point(p, 1.72) for p in (joint, east, south))
    for (u, v), (p, q) in zip(
        pairwise([a, b, c, d, e, f, a]),
        ((r, j), (j, t), (t, t), (t, j), (j, r), (r, r)),
        strict=True,
    ):
        left, right = point(u), point(v)
        triangles = [(left, right, q)]
        if p != q:
            triangles.append((left, q, p))
        for face in triangles:
            normal = face_normal(*face)
            if normal[1] <= 0:
                raise ValueError("Inverted N1 roof plane")
            s["clay"].triangle(face, normal)
        # Close the hips and valley with separate cappings.
        tube(s["valley" if u == e else "ridge"], [left, p], 0.077)
        if u in (a, b):
            tube(s["ridge"], [p, q], 0.094)
        for step in range(1, 12):
            fpart = step / 12
            ends = [
                tuple(x + (y - x) * fpart for x, y in zip(low, high, strict=True))
                for low, high in ((left, p), (right, q))
            ]
            tube(s["courses"], ends, 0.023, sides=6)
    rim = outline.difference(outline.buffer(-0.13, join_style="mitre"))
    solid(s["lip"], rim, h, h + 0.105)


def studied_roof(code, outline, height, surfaces, solid):
    """Replace generic roof equipment only on the reviewed low buildings."""
    if code == "N1":
        n1_hip(outline, height, surfaces, solid)
    elif code == "S7":
        # Seen between S6 and the blue play court. Keep the unseen rim simple.
        pad = outline.buffer(-1.55, join_style="mitre")
        field = pad.buffer(-0.37, join_style="mitre")
        solid(surfaces["trim"], pad.difference(field), height, height + 0.40)
        solid(surfaces["inset-deck"], field, height, height + 0.10)
        solid(
            surfaces["lip"],
            pad.difference(pad.buffer(-0.09, join_style="mitre")),
            height + 0.4,
            height + 0.435,
        )
    elif code == "S1":
        edge = next(
            Wall(a, b)
            for a, b in pairwise(outline.exterior.coords)
            if a[1] > -92 and b[1] > -92 and dist(a, b) > 20
        )
        for start, stop in ((0.38, 9.40), (13.22, edge.length - 0.38)):
            cover = edge.band(start, stop, -18.22, -0.36)
            if not outline.covers(cover):
                raise ValueError("S1 cover outside main block")
            solid(surfaces["trim"], cover, height, height + 0.40)
            solid(surfaces["standing"], cover, height + 0.40, height + 0.48)
            for i in range(1, 10):
                x = start + (stop - start) * i / 10
                edge.bar(
                    surfaces["lip"],
                    x - 0.017,
                    x + 0.017,
                    height + 0.48,
                    height + 0.515,
                    -18.2,
                    -0.38,
                )
    elif code == "S10":
        # The tour only shows the entry hood. Omit the speculative plant behind it.
        rim = outline.difference(outline.buffer(-0.14, join_style="mitre"))
        solid(surfaces["frame"], rim, height, height + 0.105)
    else:
        return False
    return True


def party_heights(features):
    """Only opposite, exactly coincident edges count. Do not fill narrow alleys."""
    edges = {}
    for code, props, footprint in features:
        if props["kind"] != "building":
            continue
        podium = height_break(code, footprint)
        height = props["heightM"]
        if podium:
            height *= podium.lower_floors / props["floorCount"]
        for part in getattr(footprint, "geoms", [footprint]):
            for a, b in pairwise(part.exterior.coords):
                edges[a, b] = height
    return {key: h for key, h in edges.items() if key[::-1] in edges}


def exposed_storey(contact, storey, first, last):
    return min(last, max(first, ceil(contact / storey - 1e-7)))


def section(code, edge):
    """Select by outward normal and span, never by camera position alone."""
    east, _, south = edge.normal
    width = edge.length
    if code == "N1" and south > 0.95 and width > 30:
        return "courtyard"
    if code in ("N3", "N4") and south < -0.95 and width >= 15:
        return "shade"
    if code in ("N5", "N6") and south > 0.95 and width >= 17:
        return "lab"
    if code == "N15" and south > 0.95 and width > 39:
        return "gable"
    if code == "S1" and east > 0.95 and width > 19:
        return "bays"
    if code == "S4-3-floors" and east < -0.95 and width > 25:
        return "slots"
    if code == "S5" and east > 0.4 and south < -0.7 and width > 25:
        return "dorm"
    if code == "S6" and east < -0.7 and south < -0.3 and width > 10:
        return "end"
    if code == "S11" and south > 0.97 and width > 43:
        return "cb5"
    if code == "S15" and east < -0.97 and width > 40:
        return "field"
    return None


# Profile, approximate bay spacing, sill, head, recess and pier fraction.
BAYS = {
    "courtyard": (4.2, 0.28, 0.76, 0.18, 0.08),
    "shade": (4.2, 0.30, 0.77, 0.33, 0.065),
    "lab": (5.7, 0.33, 0.78, 0.51, 0.055),
    "bays": (3.45, 0.21, 0.90, 0.39, 0.052),
    "slots": (2.4, 0.22, 0.84, 0.24, 0.24),
    "dorm": (3.4, 0.18, 0.83, 0.74, 0.045),
    "cb5": (5.7, 0.29, 0.69, 0.48, 0.036),
    "field": (4.8, 0.36, 0.65, 0.31, 0.052),
}


def wall_study(code, edge, s, inside, clear, storey, first, last):
    kind = section(code, edge)
    if not kind:
        return False
    w = edge.length

    def strip(role, left, right, bottom, top, reach):
        if clear.covers(edge.band(left, right, 0.002, reach)):
            edge.bar(
                s[role],
                left,
                right,
                bottom,
                top,
                reach - 0.05 if role == "railing" else -0.006,
                reach,
            )

    for level in range(first, last):
        base = level * storey
        top = base + storey
        if kind == "gable":
            # V102 north. The south face is nearly blank, except at the top.
            left, right = w * 0.051, w * 0.146
            windows = [Opening(left, right, base + 0.58, top - 0.72, 0.10, "spandrel")]
            if level == last - 1:
                windows.extend(
                    Opening(
                        w * (0.19 + i * 0.09),
                        w * (0.275 + i * 0.09),
                        base + 0.64,
                        top - 0.56,
                        0.17,
                    )
                    for i in range(8)
                )
            edge.story(s, "wall", base, top, windows)
            strip("trim", 0.18, w - 0.18, top - 0.28, top - 0.06, 0.17)
            continue
        if kind == "end":
            # V17, V102. Short end beside the play yard, not the long balcony run.
            openings = [
                Opening(w * 0.36, w * 0.64, base + storey * 0.28, top - 0.71, 0.18)
            ]
            edge.story(s, "wall", base, top, openings)
            strip("salmon", 0.02, w - 0.02, top - 0.40, top - 0.025, 0.13)
            for left, right in ((0.15, w * 0.27), (w * 0.73, w - 0.15)):
                strip("frame", left, right, top - 0.61, top - 0.46, 0.034)
            continue
        pitch, low, high, setback, inset = BAYS[kind]
        count = max(1, round(w / pitch))
        bay = w / count
        openings = []
        for i in range(count):
            left = (i + inset) * bay
            right = (i + 1 - inset) * bay
            if (kind == "slots" and i < 2) or (
                kind == "bays" and level == 0 and i in (0, 2)
            ):
                continue
            depth = edge.recess_depth(inside, left, right, setback)
            openings.append(
                Opening(left, right, base + low * storey, base + high * storey, depth)
            )
        edge.story(s, "wall", base, top, openings)
        if kind == "slots":
            strip("accent", 0.1, bay * 1.9, base + 0.02, top - 0.02, 0.07)
        if kind in {"bays", "dorm"}:
            for i in range(1, count):
                x = i * bay
                strip("trim", x - 0.092, x + 0.092, base + 0.02, top - 0.02, 0.24)
        if kind in {"cb5", "lab", "dorm", "field", "shade"}:
            strip("trim", 0.16, w - 0.16, top - 0.36, top - 0.035, 0.36)
        if kind == "shade" and level == last - 1:
            n = round(w / 0.72)
            for i in range(n):
                p = (i + 0.5) * w / n
                strip("sunblade", p - 0.044, p + 0.044, top - 1.39, top - 0.36, 0.34)
        if kind == "dorm" and level:
            strip("salmon", 0.16, w - 0.16, base + 0.035, base + 0.23, 0.52)
            for window in openings:
                for y in (0.52, 0.81, 1.08):
                    strip(
                        "railing",
                        window.left,
                        window.right,
                        base + y,
                        base + y + 0.052,
                        0.44,
                    )
                for x in (window.left, window.right):
                    strip(
                        "railing", x - 0.036, x + 0.036, base + 0.23, base + 1.15, 0.46
                    )
    return True
