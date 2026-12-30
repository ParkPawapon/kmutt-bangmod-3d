"""Campus-distance meshes. Preserve architectural silhouettes and building IDs."""

from math import cos, sin, tau
from random import Random

from geometry import Surface

# The wall, openings, eaves, roof forms, stair flights, brise-soleil and lower
# parapets are still authored by the same detailed generator. Never remove a
# material closing an aperture or the back face of a recessed entrance.
MICRO = frozenset(
    {
        "fronds",
        "vine",
        "vine-light",
        "vault-seam",
        "hardware",
        "joint",
        "lip",
        "mullion",
        "frit",
        "soffit",
        "solar-grid",
        "roof-bar",
        "pad",
        "casing",
        "intake",
        "supply",
    }
)


def linear_rgb(hex_value):
    def channel(c):
        return round(
            255 * (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
        )

    return bytes([*(channel(x / 255) for x in bytes.fromhex(hex_value)), 255])


def colored(glb, mesh, colors):
    if len(colors) != len(mesh.positions) * 4:
        raise ValueError("Colour and vertex counts must agree")
    material = glb.material("Campus colours", (1, 1, 1), roughness=0.75)
    result = glb.primitive(mesh, material)
    result["attributes"]["COLOR_0"] = glb.accessor(
        colors, 5121, "VEC4", 34962, len(mesh.positions), normalized=True
    )
    return result


def building_primitive(glb, surfaces, palette):
    """One opaque primitive per building, keeping each wing independently pickable."""
    mesh = Surface()
    colors = bytearray()
    for role, part in surfaces.items():
        if role in MICRO:
            continue
        offset = len(mesh.positions)
        mesh.positions.extend(part.positions)
        mesh.normals.extend(part.normals)
        mesh.indices.extend(offset + i for i in part.indices)
        colors.extend(linear_rgb(palette[role][1]) * len(part.positions))
    return colored(glb, mesh, colors)


def grove(glb, points):
    """Batch the tree locations. Slender trunks and hexagonal shaded crowns."""
    mesh = Surface()
    rng = Random(173)
    colors = bytearray()

    def point(x, y, z, normal, color):
        mesh.positions.append((x, y, z))
        mesh.normals.append(normal)
        colors.extend(linear_rgb(color))

    for p in points:
        h, r = rng.uniform(6.4, 9.8), rng.uniform(2.2, 3.5)
        base = len(mesh.positions)
        spin = rng.random() * tau
        foliage = rng.choice(("63843d", "799740", "789246", "6a8f49"))
        for y, radius, ink in (
            (0, 0.17, "574032"),
            (h * 0.45, 0.13, "574032"),
            (h * 0.37, r * 0.66, "456533"),
            (h * 0.68, r, foliage),
        ):
            for i in range(6):
                angle = i * tau / 6 + spin
                u, v = cos(angle), sin(angle)
                point(p.x + radius * u, y, -p.y + radius * v, (u, 0, v), ink)
        point(p.x, h, -p.y, (0, 1, 0), foliage)
        point(p.x, h * 0.34, -p.y, (0, -1, 0), "48653b")
        for i in range(6):
            a, b = base + i, base + (i + 1) % 6
            for j in (0, 12):
                mesh.indices.extend(
                    (a + j, a + j + 6, b + j, b + j, a + j + 6, b + j + 6)
                )
            mesh.indices.extend((a + 18, base + 24, b + 18, a + 12, b + 12, base + 25))
    name = "Campus trees"
    group = glb.append(
        "meshes", {"name": name, "primitives": [colored(glb, mesh, colors)]}
    )
    return glb.append(
        "nodes",
        {
            "name": name,
            "mesh": group,
            "extras": {
                "count": len(points),
                "placement": "Same illustrative and mapped positions as the detailed scene.",
            },
        },
    )
