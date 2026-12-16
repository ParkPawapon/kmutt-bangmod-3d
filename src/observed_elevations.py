"""Details resolved from identifiable elevations in the university atlas."""

from dataclasses import dataclass
from math import atan2, cos, pi, sin

from exterior_features import tube
from wall import Opening, Wall


@dataclass(frozen=True)
class Gallery:
    spacing: float
    bottom: float
    top: float
    recess: float
    slab: float
    guard: str


GALLERIES = {
    "N2": Gallery(6.1, 0.26, 0.80, 0.74, 0.59, "rails"),
    "N3": Gallery(7.4, 0.30, 0.72, 0.50, 0.45, "fins"),
    "N4": Gallery(8.4, 0.31, 0.72, 0.55, 0.58, "fins"),
    "N6": Gallery(5.9, 0.27, 0.78, 0.62, 0.65, "brackets"),
    "N7": Gallery(6.1, 0.22, 0.83, 0.85, 0.68, "balusters"),
    "N15": Gallery(7.3, 0.25, 0.80, 0.78, 0.76, "rails"),
    "S4-11-floors": Gallery(7.5, 0.28, 0.71, 0.58, 0.52, "parapet"),
    "S8": Gallery(7.3, 0.30, 0.79, 0.67, 0.48, "parapet"),
    "S9": Gallery(7.4, 0.27, 0.75, 0.76, 0.59, "parapet"),
}

DETAILS = {
    "N2": ["recessed front galleries", "solid end bay beside the level rails"],
    "N3": ["recessed horizontal glazing", "closely spaced top-storey shading fins"],
    "N4": ["wide projecting slab edges", "deep upper shading fins"],
    "N6": ["continuous recessed gallery bands", "vertical slab brackets"],
    "N7": [
        "recessed long laboratory gallery",
        "solid aprons and close white balusters",
    ],
    "N15": ["recessed balcony glazing", "continuous light horizontal rails"],
    "S1": ["dark entrance fascia", "light projecting entrance fins"],
    "S4-11-floors": ["horizontal upper gallery bands above the red lower podium"],
    "S7": ["deep terracotta roof fascia", "separate pale wall and canopy"],
    "S8": ["deep horizontal opening bands beside the solid central wall"],
    "S9": ["solid gallery parapets", "narrow segmented glazing on the round tower"],
    "S10": [
        "dark horizontal entrance screen",
        "deep glazed entry",
        "rounded pale projecting canopy with warm end caps",
    ],
}


def gallery_range(id_, edge, first_floor, last_floor, front, primary_entry):
    if not front or edge.length < 12 or id_ not in GALLERIES:
        return None
    if id_ == "N7":
        # The photographed gallery occupies part of the tall bar, above its lower wing.
        if first_floor == 0 or edge.length < 70:
            return None
        return (
            max(first_floor, 3),
            last_floor - 1,
            edge.length * 0.36,
            edge.length * 0.69,
        )
    if id_ == "N2":
        if not primary_entry:
            return None
        return 2, last_floor - 1, 0.35, edge.length * 0.74
    if id_ == "S4-11-floors":
        if edge.normal[2] > -0.82:
            return None
        return 3, last_floor, 0.35, edge.length - 0.35
    return max(first_floor, 1), last_floor, 0.35, edge.length - 0.35


def gallery_story(
    id_, edge, surfaces, base, storey, left, right, interior, clear, solid, *, top_floor
):
    spec = GALLERIES[id_]
    width = right - left
    bays = max(1, round(width / spec.spacing))
    pitch = width / bays
    bottom = base + storey * spec.bottom
    top = base + storey * (0.86 if spec.guard == "fins" and top_floor else spec.top)
    spans = [(left, right)]
    if id_ == "S8":
        # Leave a solid wall between the photographed stacks of openings.
        middle = (left + right) / 2
        spans = [(left, middle - 1.40), (middle + 1.40, right)]
    openings = []
    for index in range(bays):
        start = left + pitch * index + 0.15
        end = left + pitch * (index + 1) - 0.15
        for span_start, span_end in spans:
            low, high = max(start, span_start), min(end, span_end)
            if high - low > 1.0:
                depth = edge.recess_depth(interior, low, high, spec.recess)
                openings.append(Opening(low, high, bottom, top, depth))
    if id_ == "N7":
        gallery_openings = openings.copy()
        for start, end in ((0.42, left - 1.65), (right + 1.65, edge.length - 0.42)):
            count = max(1, round((end - start) / 3.6))
            spacing = (end - start) / count
            for index in range(count):
                low = start + (index + 0.23) * spacing
                high = start + (index + 0.77) * spacing
                depth = edge.recess_depth(interior, low, high, 0.21)
                openings.append(
                    Opening(
                        low, high, base + storey * 0.30, base + storey * 0.76, depth
                    )
                )
        openings.sort(key=lambda aperture: aperture.left)
    else:
        gallery_openings = openings

    if id_ == "S8":
        # S8 and S9 share edges in the plan, so fit outward slabs bay by bay.
        for aperture in gallery_openings:
            start, end = aperture.left, aperture.right
            if clear.covers(edge.band(start, end, 0.003, spec.slab)):
                solid(
                    surfaces["gallery"],
                    edge.band(start, end, -0.015, spec.slab),
                    bottom - 0.38,
                    bottom + 0.50,
                )
        return openings

    # The geometry stays inside the edge projection wherever it passes a neighbouring wing.
    projection = next(
        (
            p
            for p in (spec.slab, 0.28)
            if clear.covers(edge.band(left, right, 0.003, p))
        ),
        0,
    )
    if not projection:
        return openings
    apron = 0.48 if spec.guard in {"balusters", "parapet"} else 0.23
    for start, end in spans:
        solid(
            surfaces["gallery"],
            edge.band(start, end, -0.015, projection),
            bottom - apron,
            bottom + 0.035,
        )
    if spec.guard == "fins" and top_floor:
        count = max(1, round(width / (0.93 if id_ == "N4" else 1.14)))
        for i in range(count):
            x = left + (i + 0.5) * width / count
            solid(
                surfaces["gallery"],
                edge.band(x - 0.085, x + 0.085, 0, projection),
                bottom + 0.035,
                top,
            )
    elif spec.guard == "brackets":
        for aperture in gallery_openings[:-1]:
            x = aperture.right + 0.15
            solid(
                surfaces["gallery"],
                edge.band(x - 0.105, x + 0.105, 0, projection),
                bottom + 0.035,
                base + storey + 0.03,
            )
    elif spec.guard in {"balusters", "rails"}:
        front = projection - 0.02
        for aperture in gallery_openings:
            start, end = aperture.left, aperture.right
            if spec.guard == "balusters":
                count = max(1, round((end - start) / 0.26))
                for i in range(count + 1):
                    x = start + i * (end - start) / count
                    edge.bar(
                        surfaces["gallery-rail"],
                        x - 0.026,
                        x + 0.026,
                        bottom + 0.03,
                        bottom + 0.50,
                        front - 0.04,
                        front,
                    )
                levels = (0.50,)
            else:
                levels = (0.27, 0.51)
                for x in (start, (start + end) / 2, end):
                    edge.bar(
                        surfaces["gallery-rail"],
                        x - 0.027,
                        x + 0.027,
                        bottom + 0.03,
                        bottom + 0.57,
                        front - 0.04,
                        front,
                    )
            for level in levels:
                edge.bar(
                    surfaces["gallery-rail"],
                    start,
                    end,
                    bottom + level,
                    bottom + level + 0.06,
                    front - 0.06,
                    front,
                )
    else:
        # Solid bands continue above the slab on lower fin levels and parapet profiles.
        solid(
            surfaces["gallery"],
            edge.band(left, right, projection - 0.14, projection),
            bottom + 0.035,
            bottom + 0.53,
        )
    return openings


def entrance_screen(id_, edge, door, height, storey, clear, surfaces, solid):
    """The light hanging fins at S1 and the dark slatted screen at S10."""
    if id_ not in {"S1", "S10"}:
        return
    left, right = door.left - 0.11, door.right + 0.11
    if not clear.covers(edge.band(left, right, 0.004, 0.35)):
        return
    if id_ == "S1":
        head = storey - 0.22
        count = max(2, round((right - left) / 0.65))
        for index in range(count):
            x = left + (right - left) * (index + 0.5) / count
            solid(
                surfaces["entry-fins"],
                edge.band(x - 0.036, x + 0.036, 0.025, 0.32),
                head - 0.68,
                head,
            )
    else:
        bottom, top = height * 0.76, height - 0.10
        for row in range(6):
            y = bottom + (top - bottom) * row / 6
            edge.bar(surfaces["entry-screen"], left, right, y, y + 0.047, 0.025, 0.26)


def green_society_hood(edge, height, clear, ground, surfaces):
    """Reconstruct the visible rounded edge at the left of the S10 entrance."""
    left, right, reach = 1.05, min(7.0, edge.length * 0.32), 1.55
    if not clear.covers(edge.band(left - 0.04, right + 0.04, 0.004, reach + 0.04)):
        raise ValueError("S10 canopy leaves the reviewed exterior clearance")

    def point(along, t, thickness=0.0):
        angle = t * pi / 2
        return edge.point(
            along,
            height * 0.65 + (height * 0.35 + 0.43) * sin(angle) - thickness,
            -0.76 + (reach + 0.76) * cos(angle),
        )

    for row in range(16):
        t, next_ = row / 16, (row + 1) / 16
        a, b, c, d = (
            point(left, t),
            point(right, t),
            point(right, next_),
            point(left, next_),
        )
        e, f, g, h = (
            point(x, sample, 0.065)
            for x, sample in ((left, t), (right, t), (right, next_), (left, next_))
        )
        Wall.profiled_quad(surfaces["round-canopy"], a, b, c, d)
        Wall.profiled_quad(surfaces["round-canopy"], h, g, f, e)
        Wall.profiled_quad(surfaces["round-canopy-edge"], d, h, e, a)
        Wall.profiled_quad(surfaces["round-canopy-edge"], g, c, b, f)

    for index in range(14):
        x = left + (right - left) * index / 13
        tube(
            surfaces["round-canopy-edge" if index in (0, 13) else "roof-bar"],
            [point(x, step / 16, -0.014) for step in range(17)],
            0.045 if index in (0, 13) else 0.017,
            sides=6,
        )
    for t in (0.0, 1.0):
        tube(
            surfaces["roof-bar"],
            [point(left, t, 0.035), point(right, t, 0.035)],
            0.04,
            sides=6,
        )
    for x in (left + 0.24, right - 0.24):
        tube(
            surfaces["roof-bar"],
            [edge.point(x, height - 0.06, -0.74), edge.point(x, height + 0.39, -0.74)],
            0.068,
        )
        if ground.covers(edge.band(x - 0.11, x + 0.11, reach - 0.14, reach + 0.08)):
            tube(
                surfaces["roof-bar"],
                [
                    edge.point(x, 0.03, reach - 0.035),
                    edge.point(x, height * 0.65 + 0.06, reach - 0.035),
                ],
                0.11,
            )


def round_tower_shell(outline, bottom, top, target, surfaces):
    """Cut a narrow recessed strip in S9's curved wall, from its visible side."""
    center = outline.centroid
    direction = atan2(target.y - center.y, target.x - center.x)
    corners = list(outline.exterior.coords)[:-1]
    seam = min(
        range(len(corners)),
        key=lambda i: abs(
            (atan2(corners[i][1] - center.y, corners[i][0] - center.x) - direction + pi)
            % (2 * pi)
            - pi
        ),
    )
    interior = outline.buffer(0.002)
    # Make the slot one chord wide; its width follows the already modeled circle.
    for index, (start, end) in enumerate(zip(corners, corners[1:] + corners[:1])):
        edge = Wall(start, end)
        if index != seam:
            edge.panel(surfaces["wall"], 0, edge.length, bottom, top)
            continue
        low, high = bottom + 0.20, top - 0.54
        left, right = edge.length * 0.08, edge.length * 0.92
        depth = edge.recess_depth(interior, left, right, 0.18)
        edge.story(
            surfaces, "wall", bottom, top, [Opening(left, right, low, high, depth)]
        )
        count = max(2, round((high - low) / 0.85))
        for row in range(1, count):
            level = low + (high - low) * row / count
            edge.bar(
                surfaces["tower-slot"],
                left,
                right,
                level - 0.025,
                level + 0.025,
                -depth + 0.008,
                -depth + 0.07,
            )
