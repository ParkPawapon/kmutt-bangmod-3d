"""Reusable branching trees. Positions outside the OSM sample are illustrative."""

from dataclasses import dataclass
from math import cos, sin
from random import Random

from shapely import prepare
from shapely.geometry import Point

from exterior_features import cross, tube, unit
from facades import paint
from finishes import tile
from geometry import Surface
from overview import grove


def spray(mesh, uv, point, length, azimuth, rise, roll):
    # Leaf sprays radiate outwards from the twig, with a mix of upright
    # and drooping ends. Both front and back are visible from pedestrian height.
    direction = unit((cos(azimuth), rise, sin(azimuth)))
    width = unit((-sin(azimuth), roll, cos(azimuth)))
    normal = unit(cross(width, direction))
    start = len(uv)
    for u, v in ((0, 1), (1, 1), (1, 0), (0, 0)):
        mesh.positions.append(
            tuple(
                p + length * ((u - 0.5) * w + (1 - v) * d)
                for p, w, d in zip(point, width, direction, strict=True)
            )
        )
        mesh.normals.append(normal)
        uv.append((u, v))
    mesh.indices.extend([start + i for i in (0, 1, 2, 0, 2, 3)])


def tree_template(glb, index):
    rng = Random(115 + index)
    wood, crown = Surface(), Surface()
    uv = []
    width = (2.75, 3.5, 2.36, 3.0)[index % 4]
    lean = rng.uniform(-0.33, 0.33)
    tube(
        wood, [(0, 0, 0), (0.1, 1.5, 0), (lean, 3.1, 0), (0, 4.9, 0.12)], 0.16, sides=10
    )
    for i in range(12):
        t = i / 12
        a = 2.40 * i + rng.uniform(-0.24, 0.24)
        reach = (1 - 0.6 * t) * width * rng.uniform(0.7, 1.05)
        y = 3.6 + 3.9 * t + rng.uniform(-0.38, 0.38)
        elbow = (0.46 * reach * cos(a), y - 0.81, 0.46 * reach * sin(a))
        tube(
            wood,
            [(lean, 3.07, 0), elbow, (reach * cos(a), y, reach * sin(a))],
            0.066,
            sides=6,
        )
        for j in range(4):
            theta = a + (j - 1.5) * 0.35
            distance = reach * rng.uniform(0.74, 1.11)
            end = (
                distance * cos(theta),
                y + rng.uniform(-0.4, 0.6),
                distance * sin(theta),
            )
            tube(wood, [elbow, end], 0.024, sides=6)
            for k in range(6):
                spray(
                    crown,
                    uv,
                    end,
                    rng.uniform(1.2, 2.28),
                    theta + 1.08 * k,
                    rng.uniform(-0.56, 1.37),
                    rng.uniform(-1.35, 1.35),
                )
    bark = paint(glb, "Landscape bark", "544333")
    color = ("b2cb8d", "98b68b", "b5c994", "92b080")[index % 4]
    leaves = paint(glb, "Leaf canopy #" + color, color, roughness=0.76)
    glb.texture(leaves, "leaf", tile("leaf"))
    glb.doc["materials"][leaves].update(
        alphaMode="MASK", alphaCutoff=0.43, doubleSided=True
    )
    return glb.append(
        "meshes",
        {
            "name": f"Branch study {index + 1}",
            "primitives": [
                glb.primitive(wood, bark),
                glb.primitive(crown, leaves, uvs=uv),
            ],
        },
    )


@dataclass(frozen=True)
class ApproachTree:
    reference: str
    point: Point
    radius_scale: float
    height_scale: float


def plant(glb, usable, park, mapped, arrivals, framed=(), *, overview=False):
    rng = Random("Bangmod park and avenue")
    prepare(usable)
    prepare(park)
    points = [p for p in mapped if usable.covers(p)]
    surveyed = len(points)
    left, bottom, right, top = map(int, usable.bounds)
    for x in range(left, right, 7):
        for y in range(bottom, top, 7):
            p = Point(x + rng.uniform(-3, 3), y + rng.uniform(-3, 3))
            if not usable.covers(p) or rng.random() > (
                0.92 if park.covers(p) else 0.48
            ):
                continue
            if all(p.distance(q) > 5.4 for q in points):
                points.append(p)
    points = [p for i, p in enumerate(points) if i < surveyed or not arrivals.covers(p)]
    points = [
        p
        for i, p in enumerate(points)
        if i < surveyed or all(p.distance(tree.point) > 4.8 for tree in framed)
    ]
    first_framed = len(points)
    points.extend(tree.point for tree in framed)
    if overview:
        yield grove(glb, points)
        return
    templates = [tree_template(glb, i) for i in range(8)]
    for i, p in enumerate(points):
        radius = rng.uniform(0.64, 1.04)
        height = rng.uniform(0.74, 1.37)
        tree = framed[i - first_framed] if i >= first_framed else None
        if tree:
            radius, height = tree.radius_scale, tree.height_scale
        yield glb.append(
            "nodes",
            {
                "name": f"Tree {i + 1:03d}",
                "mesh": rng.choice(templates),
                "translation": [p.x, 0, -p.y],
                "scale": [radius, height, radius],
                "extras": {
                    "castsShadow": True,
                    "placement": "OSM" if i < surveyed else "illustrative",
                    "form": "Illustrative, not a species or height survey.",
                    **({"reference": tree.reference} if tree else {}),
                },
            },
        )
    print(
        f"Planting: {len(points)} trees, {surveyed} mapped positions, {len(templates)} shared meshes"
    )
