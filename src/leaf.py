"""Optional foliage authoring. The published cutout is stored in leaf.png."""

from math import cos, sin
from pathlib import Path
from random import Random

import skia


def leaf_spray():
    # A branched, alpha-tested spray. The mask cuts out real gaps between leaflets.
    rng = Random(422)
    surface = skia.Surface(512, 512)
    canvas = surface.getCanvas()
    canvas.clear(skia.ColorTRANSPARENT)

    def polygon(points, fill):
        path = skia.Path()
        path.addPoly(points, True)
        canvas.drawPath(path, skia.Paint(Color=skia.Color(*fill)))

    def shoot(x, y, angle, length, level):
        end = (x + cos(angle) * length, y + sin(angle) * length)
        canvas.drawLine(
            x, y, *end, skia.Paint(Color=skia.Color(101, 91, 47), StrokeWidth=level + 1)
        )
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
                polygon(pts, fill=(int(154 * v), int(184 * v), int(86 * v), 255))
                polygon(
                    [pts[i] for i in (0, 1, 2, 3)],
                    fill=(int(177 * v), int(203 * v), int(103 * v), 255),
                )

    for angle in (-1.91, -1.54, -1.22):
        shoot(256, 506, angle, rng.uniform(315, 375), 2)
    return bytes(surface.makeImageSnapshot().encodeToData(skia.kPNG, 100))


if __name__ == "__main__":
    Path(__file__).with_suffix(".png").write_bytes(leaf_spray())
