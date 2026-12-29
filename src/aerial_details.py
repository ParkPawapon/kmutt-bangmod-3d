"""Roof features interpreted from identifiable KMUTT aerial photographs."""

from math import cos, radians, sin

from shapely.geometry import Point, Polygon, box

from exterior_features import tube

AERIAL_DETAILS = {
    "N7": (104, ["raised glazed rooflight", "low rooflight curb and transverse bars"]),
    "N9": (104, ["row of rooftop mechanical units", "fan grilles and supporting curb"]),
    "S9": (
        24,
        [
            "photovoltaic modules on the round roof",
            "curved parapet",
            "access shelter",
            "two raised metal cylinders and exposed pipework",
        ],
    ),
    "N12": (105, ["two photovoltaic banks", "framed modules and separation aisle"]),
    "N13": (105, ["green paneled roof infill behind the white trellis"]),
    "S14": (105, ["repeating roof seams and pale end flashing"]),
}


def local_plane(center, degrees):
    angle = radians(degrees)
    c, s = cos(angle), sin(angle)

    def to_site(x, y):
        return center[0] + x * c - y * s, center[1] + x * s + y * c

    return to_site


def local_rect(transform, x0, y0, x1, y1):
    return Polygon(
        [transform(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    )


def n7_rooflight(roof, height, surfaces, solid):
    curb = box(63.2, 255.2, 71.8, 260.7)
    if not roof.covers(curb):
        raise ValueError("N7 rooflight leaves the upper roof")
    solid(surfaces["roof-light-curb"], curb, height, height + 0.25)
    solid(
        surfaces["roof-light"],
        box(63.35, 255.35, 71.65, 260.55),
        height + 0.25,
        height + 0.34,
    )
    for index in range(10):
        x = 63.38 + index * 0.91
        solid(
            surfaces["roof-bar"],
            box(x, 255.32, x + 0.048, 260.58),
            height + 0.34,
            height + 0.39,
        )
    solid(
        surfaces["roof-bar"],
        box(63.33, 257.92, 71.68, 257.98),
        height + 0.34,
        height + 0.39,
    )


def fibo_units(roof, height, surfaces, solid):
    # Camera 104 shows a bank along one long edge. Counts and mounting locations
    # describe the visible pattern and remain photo estimates.
    origin = (18.8, 335.7)
    frame = local_plane(origin, -20.6)
    curb = local_rect(frame, 0.80, 0.35, 32.3, 2.45)
    if not roof.covers(curb):
        raise ValueError("FIBO mechanical curb leaves the roof")
    solid(surfaces["roof-light-curb"], curb, height, height + 0.24)
    for index in range(13):
        x = 1.2 + index * 2.47
        unit = local_rect(frame, x, 0.56, x + 1.76, 2.22)
        solid(surfaces["roof-unit"], unit, height + 0.24, height + 1.10)
        for row in range(6):
            z = height + 0.35 + row * 0.10
            for edge in (0.56, 2.22):
                blade = local_rect(
                    frame, x + 0.10, edge - 0.035, x + 1.66, edge + 0.035
                )
                solid(surfaces["roof-grille"], blade, z, z + 0.043)
        for offset in (0.45, 1.31):
            e, n = frame(x + offset, 1.38)
            grille = Point(e, n).buffer(0.33, quad_segs=5)
            solid(surfaces["roof-grille"], grille, height + 1.10, height + 1.13)
            solid(
                surfaces["roof-bar"],
                Point(e, n).buffer(0.09, quad_segs=4),
                height + 1.15,
                height + 1.18,
            )
            for bar in range(-2, 3):
                dx = bar * 0.093
                span = (0.30**2 - dx**2) ** 0.5
                solid(
                    surfaces["roof-bar"],
                    box(e + dx - 0.012, n - span, e + dx + 0.012, n + span),
                    height + 1.13,
                    height + 1.15,
                )


def n12_solar(roof, height, surfaces, solid):
    frame = local_plane((-93.7, 73.0), 48)
    for bank in (-1, 1):
        start = -5.70 if bank < 0 else 0.61
        for row in range(5):
            for col in range(13):
                x, y = -10.60 + col * 1.60, start + row * 1.00
                panel = local_rect(frame, x, y, x + 1.55, y + 0.94)
                if not roof.buffer(-0.45).covers(panel):
                    raise ValueError(
                        "N12 photovoltaic module leaves the roof clearance"
                    )
                solid(surfaces["roof-bar"], panel, height + 0.075, height + 0.171)
                solid(
                    surfaces["solar"],
                    local_rect(frame, x + 0.035, y + 0.035, x + 1.515, y + 0.905),
                    height + 0.171,
                    height + 0.182,
                )
                for offset in (0.48, 0.97):
                    solid(
                        surfaces["solar-grid"],
                        local_rect(
                            frame, x + offset, y + 0.035, x + offset + 0.016, y + 0.905
                        ),
                        height + 0.182,
                        height + 0.191,
                    )


def greenhouse_panels(edge, interior, height, surfaces, solid):
    """A shallow green pane grid set inward from the N13 trellis."""
    left, right = 1.3, edge.length - 1.65
    outline = edge.band(left, right, -6.5, -2.9)
    if not interior.covers(outline):
        raise ValueError("N13 paneled roof strip leaves the mapped footprint")
    solid(surfaces["roof-light-curb"], outline, height, height + 0.17)
    count = max(1, round((right - left) / 1.23))
    for column in range(count):
        start = left + (right - left) * column / count
        end = left + (right - left) * (column + 1) / count
        for row in range(3):
            inner = -6.5 + row * 1.2
            solid(
                surfaces[
                    "greenhouse-pane" if (column + row) % 3 else "greenhouse-pane-dark"
                ],
                edge.band(start + 0.025, end - 0.025, inner + 0.03, inner + 1.17),
                height + 0.17,
                height + 0.196,
            )


def s14_flashing(bounds, height_at, lettering, surfaces):
    """Apply light standing seams to the existing barrel section."""
    west, south, east, north = bounds
    sign_left, sign_south, sign_right, sign_north = lettering
    for row in range(1, 49):
        n = south + (north - south) * row / 49
        # The existing texture-backed lettering is deliberately kept clear.
        spans = (
            [(west, sign_left - 0.12), (sign_right + 0.12, east)]
            if sign_south - 0.12 < n < sign_north + 0.12
            else [(west, east)]
        )
        for left, right in spans:
            points = [
                (
                    left + (right - left) * i / 32,
                    height_at(left + (right - left) * i / 32) + 0.034,
                    -n,
                )
                for i in range(33)
            ]
            tube(surfaces["vault-seam"], points, 0.022, sides=6)
    for n in (south + 0.02, north - 0.02):
        points = [
            (
                west + (east - west) * i / 40,
                height_at(west + (east - west) * i / 40),
                -n,
            )
            for i in range(41)
        ]
        tube(surfaces["roof-bar"], points, 0.075, sides=6)
