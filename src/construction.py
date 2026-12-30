"""Exterior construction details. These sections illustrate scale, not measured equipment."""

from math import cos, pi, sin

from shapely.geometry import Point

from wall import Wall


def service_bank(outline, height, surfaces, solid, *, reserved=None):
    """Fit a small screened service bank inside the highest flat roof."""
    if outline.area < 480 or height < 10:
        return
    edges = sorted(
        (
            Wall(a, b)
            for a, b in zip(outline.exterior.coords, list(outline.exterior.coords)[1:])
        ),
        key=lambda e: -e.length,
    )
    usable = outline.buffer(-1.4)
    if reserved is not None:
        usable = usable.difference(reserved.buffer(0.65))
    for edge in edges:
        if edge.length < 12:
            return
        count = min(5, max(2, round(outline.area / 660)))
        length = count * 1.62 + 0.55
        for fraction in (0.30, 0.66, 0.5):
            start = edge.length * fraction - length / 2
            pad = edge.band(start, start + length, -4.6, -2.35)
            if not usable.covers(pad):
                continue
            solid(surfaces["pad"], pad, height, height + 0.16)
            metal = surfaces["casing"]
            dark = surfaces["intake"]
            for i in range(count):
                x = start + 0.3 + 1.62 * i
                solid(
                    metal,
                    edge.band(x, x + 1.36, -4.15, -2.85),
                    height + 0.16,
                    height + 1.20,
                )
                # Louvered side intake and concentric top grille over a dark fan well.
                edge.panel(
                    dark, x + 0.12, x + 1.24, height + 0.28, height + 1.04, -2.84
                )
                for j in range(6):
                    y = height + 0.33 + j * 0.12
                    edge.bar(metal, x + 0.1, x + 1.26, y, y + 0.036, -2.85, -2.79)
                e, _, s = edge.point(x + 0.68, 0, -3.5)
                fan = Point(e, -s)
                solid(dark, fan.buffer(0.51, quad_segs=5), height + 1.2, height + 1.235)
                for r in (0.14, 0.33, 0.48):
                    solid(
                        metal,
                        fan.buffer(r, quad_segs=5).difference(
                            fan.buffer(r - 0.024, quad_segs=5)
                        ),
                        height + 1.235,
                        height + 1.267,
                    )
                for angle in (0, pi / 2):
                    ray = Wall(
                        (e - 0.5 * cos(angle), -s - 0.5 * sin(angle)),
                        (e + 0.5 * cos(angle), -s + 0.5 * sin(angle)),
                    )
                    solid(
                        metal,
                        ray.band(0, 1, -0.014, 0.014),
                        height + 1.267,
                        height + 1.282,
                    )
            for depth in (-4.44, -4.32):
                solid(
                    metal,
                    edge.band(
                        start + 0.14, start + length - 0.14, depth, depth + 0.079
                    ),
                    height + 0.16,
                    height + 0.28,
                )
            return


def library_portal(edge, door, storey, surfaces):
    """Frame the three-storey curtain wall and the double door at its foot."""
    left, right = door.left, door.right
    top = 3 * storey
    frame = surfaces["mullion"]
    for x in (left, right):
        edge.bar(frame, x - 0.063, x + 0.063, door.bottom, top, -0.07, 0.092)
    for y in (top - 0.06, storey * 1.65, storey * 2.68):
        edge.bar(frame, left, right, y - 0.032, y + 0.032, 0.0, 0.08)
    mid = (left + right) / 2
    for x in (mid - 1.52, mid + 1.52):
        edge.bar(
            frame,
            x - 0.042,
            x + 0.042,
            door.bottom,
            door.bottom + 2.43,
            -door.depth,
            -door.depth + 0.09,
        )
    edge.bar(
        frame,
        mid - 1.56,
        mid + 1.56,
        door.bottom + 2.4,
        door.bottom + 2.52,
        -door.depth,
        -door.depth + 0.09,
    )
    # The low strip of frosting continues across both sliding leaves.
    for i in range(2):
        x = mid + (i - 1) * 1.5 + 0.03
        edge.panel(
            surfaces["frit"],
            x,
            x + 1.44,
            door.bottom + 0.94,
            door.bottom + 1.02,
            -door.depth + 0.01,
        )
    for i in range(1, 6):
        x = left + i * (right - left) / 6
        for a, b in (
            (storey * 1.65 + 0.04, storey * 2 - 0.05),
            (storey * 2 + 0.05, storey * 2.68 - 0.04),
        ):
            edge.bar(frame, x - 0.032, x + 0.032, a, b, -0.18, 0.06)


def tower_entry(edge, surfaces, storey):
    """FIBO base glazing set back behind the inclined supports."""
    start, end = 0.435 * edge.length, 0.953 * edge.length
    for i in range(9):
        x = start + (end - start) * i / 9
        b = start + (end - start) * (i + 1) / 9
        edge.panel(surfaces["glass"], x, b, 0.12, storey, 0.039)
        edge.bar(surfaces["mullion"], x - 0.024, x + 0.024, 0.1, storey, 0.04, 0.104)
    edge.bar(surfaces["mullion"], end - 0.024, end + 0.024, 0.1, storey, 0.04, 0.104)
    edge.bar(surfaces["mullion"], start, end, 2.47, 2.54, 0.04, 0.105)
    edge.bar(surfaces["trim"], start, end, storey - 0.16, storey, 0.028, 0.51)
