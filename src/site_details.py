"""Street-scale illustration. Keep path alignments separate from inferred fittings."""

from collections import defaultdict
from itertools import pairwise
from math import hypot

from shapely import get_parts, prepare, union_all
from shapely.geometry import Point, Polygon, box

from exterior_features import tube
from facades import paint, solid
from geometry import Surface
from wall import Wall


def bench(edge, x, surfaces):
    for i in range(5):
        d = 0.1 * i
        solid(
            surfaces["Slatted teak"],
            edge.band(x - 0.96, x + 0.96, d, d + 0.085),
            0.46,
            0.505,
        )
    for side in (x - 0.73, x + 0.73):
        for d in (0.06, 0.38):
            solid(
                surfaces["Seat frames"],
                edge.band(side - 0.034, side + 0.034, d, d + 0.066),
                0.022,
                0.462,
            )
        solid(
            surfaces["Seat frames"],
            edge.band(side - 0.036, side + 0.036, 0.42, 0.49),
            0.45,
            0.9,
        )
    for i in range(3):
        edge.bar(
            surfaces["Slatted teak"],
            x - 0.96,
            x + 0.96,
            0.57 + i * 0.125,
            0.67 + i * 0.125,
            0.37,
            0.416,
        )


def lamp(edge, x, surfaces):
    steel = surfaces["Light standards"]

    def point(h, d):
        return edge.point(x, h, d)

    tube(steel, [point(0.026, 0.25), point(0.42, 0.25)], 0.122)
    tube(
        steel,
        [point(0.42, 0.25), point(4.73, 0.25), point(4.96, 0.12), point(5, -0.46)],
        0.06,
    )
    solid(steel, edge.band(x - 0.14, x + 0.14, -0.73, -0.29), 4.89, 5.015)
    solid(
        surfaces["Lamp glass"],
        edge.band(x - 0.113, x + 0.113, -0.69, -0.33),
        4.86,
        4.89,
    )


def floodlights(track, free, surfaces, sites):
    """The court photograph shows high masts. The coordinates here are illustrative."""
    west, south, east, north = track.bounds
    steel = surfaces["Light standards"]
    for x, direction in ((west, -1), (east, 1)):
        for along in (south + 33, north - 33):
            for dy in (0, 4, -4, 8, -8, 12, -12):
                px, py = x + direction * 1.6, along + dy
                pad = box(px - 0.85, py - 1.95, px + 0.85, py + 1.95)
                if not free.covers(pad):
                    continue
                solid(
                    surfaces["Ballast"],
                    box(px - 0.42, py - 0.42, px + 0.42, py + 0.42),
                    0,
                    0.48,
                )
                tube(steel, [(px, 0.43, -py), (px, 17.9, -py)], 0.14, sides=12)
                for level in (16.6, 17.35):
                    tube(
                        steel, [(px, level, -py - 1.71), (px, level, -py + 1.71)], 0.065
                    )
                    for j in range(-2, 3):
                        center = -py + j * 0.69
                        tube(
                            steel,
                            [
                                (px - 0.29 * direction, level, center),
                                (px, level, center),
                            ],
                            0.303,
                            sides=12,
                        )
                        tube(
                            surfaces["Lamp glass"],
                            [
                                (px - 0.315 * direction, level, center),
                                (px - 0.294 * direction, level, center),
                            ],
                            0.246,
                            sides=12,
                        )
                sites.append(Point(px, py))
                break


def amenities(glb, track, free, walks):
    surfaces = defaultdict(Surface)
    sites = []
    prepare(free)
    floodlights(track, free, surfaces, sites)
    poles = len(sites)
    for path in get_parts(walks):
        if path.geom_type != "Polygon":
            continue
        for ring in (path.exterior, *path.interiors):
            for a, b in pairwise(ring.coords):
                if hypot(a[0] - b[0], a[1] - b[1]) < 7:
                    continue
                for edge in [Wall(a, b), Wall(b, a)]:
                    for m in range(4, int(edge.length) - 2, 16):
                        if not free.covers(edge.band(m - 1.2, m + 1.2, 0.05, 0.94)):
                            continue
                        x, _, z = edge.point(m, 0, 0.52)
                        p = Point(x, -z)
                        if any(q.distance(p) < 11 for q in sites):
                            continue
                        maker = lamp if len(sites) % 3 != 1 else bench
                        origin = edge.point(0, 0, 0.32)
                        end = edge.point(edge.length, 0, 0.32)
                        maker(
                            Wall((origin[0], -origin[2]), (end[0], -end[2])),
                            m,
                            surfaces,
                        )
                        sites.append(p)
    colors = {
        "Light standards": "586163",
        "Slatted teak": "916247",
        "Lamp glass": "e0e2d8",
        "Ballast": "989483",
        "Seat frames": "374143",
    }
    print(
        f"Site furniture: {poles} floodlight masts, {len(sites) - poles} path fixtures"
    )
    return [
        glb.primitive(
            surface,
            paint(
                glb,
                name,
                colors[name],
                metallic=0.42 if name == "Light standards" else 0,
            ),
        )
        for name, surface in surfaces.items()
    ], sites


def paint_drives(glb, edges, road, verge):
    prepare(road)
    prepare(verge)
    white, red = Surface(), Surface()
    for line in edges:
        for a, b in pairwise(line.coords):
            if hypot(a[0] - b[0], a[1] - b[1]) < 9:
                continue
            edge = Wall(a, b)
            for m in range(3, int(edge.length) - 3, 5):
                stroke = edge.band(m, m + 1.86, -0.052, 0.052)
                if road.covers(stroke):
                    pts = [
                        edge.point(m + i, 0.048, j)
                        for i, j in (
                            (0, 0.052),
                            (1.86, 0.052),
                            (1.86, -0.052),
                            (0, -0.052),
                        )
                    ]
                    edge.quad(white, *pts, (0, 1, 0))
            # Only paint straight sections with a continuous kerb outside the drive.
            for side in (Wall(a, b), Wall(b, a)):
                for m in range(2, int(edge.length) - 3, 2):
                    if not verge.covers(side.band(m, m + 2, 2.56, 2.75)):
                        continue
                    for i, surface in enumerate([white, red]):
                        left = m + i
                        for w, facing in [(2.555, -1), (2.749, 1)]:
                            points = [
                                side.point(left + u, v, w)
                                for u, v in [
                                    (0, 0.047),
                                    (0.99, 0.047),
                                    (0.99, 0.145),
                                    (0, 0.145),
                                ]
                            ]
                            side.quad(
                                surface,
                                *(points if facing > 0 else points[::-1]),
                                tuple(n * facing for n in side.normal),
                            )
                        side.quad(
                            surface,
                            *(
                                side.point(left + u, 0.145, w)
                                for u, w in [
                                    (0, 2.749),
                                    (0.99, 2.749),
                                    (0.99, 2.555),
                                    (0, 2.555),
                                ]
                            ),
                            (0, 1, 0),
                        )
    return [
        glb.primitive(surface, paint(glb, f"Drive markings #{color}", color))
        for surface, color in [(white, "e1dfcf"), (red, "ae392c")]
        if surface.indices
    ]


def learning_garden(glb, open_space, walks, paths, furniture):
    """Two rows of bent white frames facing S4. Clear the walked surfaces at grade."""
    ribs, shoes = Surface(), Surface()
    supported = open_space.difference(walks).difference(paths.buffer(0.70))
    blocked = []
    for x0, count, north in [(67, 5, -88), (84, 7, -83)]:
        for i in range(count):
            x = x0 + 3.18 * i
            post = box(x - 0.34, north - 0.34, x + 0.34, north + 0.34)
            span = box(x - 0.41, north - 13, x + 0.41, north + 0.41)
            if (
                not supported.covers(post)
                or not open_space.covers(span)
                or any(f.distance(span) < 0.6 for f in furniture)
            ):
                continue
            solid(shoes, post, 0.01, 0.25)
            # Extrude the chamfered section in the vertical plane. Rotate about the local axes
            # and keep the same winding on the sides and caps.
            web = Polygon(
                [
                    (0, 0),
                    (0, 3.74),
                    (3.9, 6.4),
                    (12.72, 6.4),
                    (12.72, 6.02),
                    (4.11, 5.83),
                    (0.49, 3.44),
                    (0.49, 0),
                ]
            )
            panel = Surface()
            solid(panel, web, -0.21, 0.21)
            for start in range(0, len(panel.indices), 3):
                a, b, c = panel.indices[start : start + 3]
                nx, ny, nz = panel.normals[a]
                normal = (-ny, -nz, nx)
                ribs.triangle(
                    tuple(
                        (x - v, 0.24 - w, -north + u)
                        for u, v, w in (
                            panel.positions[a],
                            panel.positions[b],
                            panel.positions[c],
                        )
                    ),
                    normal,
                )
            blocked.append(span)
    if len(blocked) < 7:
        raise ValueError(f"Too few Learning Garden frames: {len(blocked)}")
    return [
        glb.primitive(ribs, paint(glb, "Learning Garden frames", "e6e8e6")),
        glb.primitive(shoes, paint(glb, "Garden footings", "94999a")),
    ], union_all(blocked)
