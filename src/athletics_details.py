"""Visible court and goal outlines from the KMUTT aerial panorama."""

from math import cos, pi, sin

from shapely import union_all
from shapely.geometry import LineString, Point, box

from exterior_features import tube
from geometry import Surface

ATHLETICS_SOURCE = "https://www.kmutt.ac.th/virtual/bangmod/#media-index=105"


def painted_courts(track, field):
    """Two hard courts in the track's semicircular ends, outside the grass pitch."""
    courts, paint = [], []
    for x, y in ((-145.1, -121.7), (-145.1, -11.1)):
        left, right = x - 17.5, x + 17.5
        south, north = y - 7.8, y + 7.8
        court = box(left, south, right, north)
        if not track.buffer(-6.8).covers(court) or court.intersects(field):
            raise ValueError(
                "Sport court leaves the infield or overlaps the grass pitch"
            )
        courts.append(court)
        outline = box(left + 0.21, south + 0.21, right - 0.21, north - 0.21)
        marks = [
            outline.boundary,
            LineString([(x, south + 0.21), (x, north - 0.21)]),
            Point(x, y).buffer(1.85, quad_segs=16).boundary,
        ]
        for side in (-1, 1):
            basket = x + side * 15.9
            baseline = x + side * 17.29
            key = x + side * 11.15
            start, end = sorted((baseline, key))
            marks.append(box(start, y - 2.40, end, y + 2.40).boundary)
            marks.append(
                LineString(
                    [
                        (
                            basket - side * 6.65 * cos(i * pi / 36 - pi / 2),
                            y + 6.65 * sin(i * pi / 36 - pi / 2),
                        )
                        for i in range(37)
                    ]
                )
            )
        paint.append(union_all(marks).buffer(0.045).intersection(court))
    return union_all(courts), union_all(paint)


def football_goals(field):
    """White uprights, back supports and a coarse net visible at orbit distance."""
    corners = list(field.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b, c, d = (complex(*point) for point in corners)
    if abs(b - a) < abs(d - a):
        a, b, c, d = b, c, d, a
    middle = (a + c) / 2
    axis, cross = (b - a) / 2, (d - a) / abs(d - a)
    frame, net = Surface(), Surface()
    for side in (-1, 1):
        center = middle + side * axis * 0.94
        outward = side * axis / abs(axis)

        def point(along, depth, height, *, center=center, outward=outward):
            p = center + along * cross + depth * outward
            return p.real, height + 0.065, -p.imag

        left, right, top = -3.66, 3.66, 2.44
        tube(
            frame,
            [
                point(left, 0, 0),
                point(left, 0, top),
                point(right, 0, top),
                point(right, 0, 0),
            ],
            0.055,
            sides=8,
        )
        tube(
            frame,
            [
                point(left, 0, 0),
                point(left, 1.52, 0),
                point(right, 1.52, 0),
                point(right, 0, 0),
            ],
            0.043,
        )
        for i in range(19):
            x = left + (right - left) * i / 18
            tube(
                net,
                [point(x, 0, top), point(x, 0.76, top * 0.82), point(x, 1.52, 0)],
                0.010,
                sides=6,
            )
        for level in range(1, 7):
            t = level / 7
            if t < 0.82:
                depth = 1.52 - 0.76 * t / 0.82
            else:
                depth = 0.76 * (1 - t) / 0.18
            tube(
                net,
                [point(left, depth, top * t), point(right, depth, top * t)],
                0.010,
                sides=6,
            )
    return frame, net
