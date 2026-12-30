"""Verify source metadata, exported plan containment and face winding for aerial detail."""

import json
from math import hypot

from shapely.geometry import MultiPoint, Point, box

from aerial_details import AERIAL_DETAILS
from athletics_details import ATHLETICS_SOURCE
from build import DATA, PREFIX
from exterior_features import cross, subtract
from geometry import load_footprints
from roof_studies import S14_MAIN, S14_SIGN_BOUNDS, TOUR
from verify_joinery import vectors
from verify_web_model import positions, read

ROOF_FINISHES = {
    "N7": ("Rooflight glazing", "Roof curb", "Roof fitting metal"),
    "N9": ("Mechanical housing", "Fan grille backing", "Roof fitting metal"),
    "S9": (
        "Photovoltaic glass",
        "Photovoltaic divisions",
        "Roof fitting metal",
        "Deck cylinders",
        "Terrace pipe",
    ),
    "N12": ("Photovoltaic glass", "Photovoltaic divisions"),
    "N13": ("Greenhouse roof panels", "Greenhouse roof shadow panels"),
    "S14": ("Vault seams", "Roof fitting metal"),
}


def check_faces(document, binary, primitive, points, label, *, minimum_cosine=0.62):
    normal_id = primitive["attributes"]["NORMAL"]
    normals = vectors(document, binary, normal_id, "<3b", 3)
    index_id = primitive["indices"]
    wide = document["accessors"][index_id]["componentType"] == 5125
    indices = vectors(
        document, binary, index_id, "<I" if wide else "<H", 4 if wide else 2
    )
    for i in range(0, len(indices), 3):
        ids = [index[0] for index in indices[i : i + 3]]
        a, b, c = (points[index] for index in ids)
        normal = cross(subtract(a, b), subtract(a, c))
        length = hypot(*normal)
        if length < 1e-9:
            raise ValueError(f"{label}: collapsed face {i // 3}")
        for index in ids:
            mapped = normals[index]
            dot = sum(x * y for x, y in zip(normal, mapped, strict=True))
            cosine = dot / (length * hypot(*mapped))
            if cosine < minimum_cosine:
                raise ValueError(
                    f"{label}: face {i // 3} normal agreement {cosine:.3f}"
                )
    return len(indices) // 3


def main():
    document, binary = read("detail")
    raw = json.loads((DATA / f"{PREFIX}.geojson").read_text(encoding="utf-8"))
    footprints = {id_: shape for id_, _, shape in load_footprints(raw)[0]}
    checked, triangle_count = set(), 0
    sport_name = "Aerial study courts and goals"
    for node in document["nodes"]:
        if "mesh" not in node:
            continue
        id_ = node.get("extras", {}).get("featureId")
        courts = node["name"] == sport_name
        if id_ not in ROOF_FINISHES and not courts:
            continue
        if courts:
            expected = {"Court finish", "Goal frame", "Goal net"}
            if node["extras"]["source"] != ATHLETICS_SOURCE:
                raise ValueError("The court source is missing")
        else:
            expected = set(ROOF_FINISHES[id_])
            camera, details = AERIAL_DETAILS[id_]
            evidence = node["extras"]["roofDetails"]
            if (
                evidence["source"] != f"{TOUR}#media-index={camera}"
                or evidence["observed"] != details
            ):
                raise ValueError(f"{id_}: stale roof evidence")
        found = set()
        for primitive in document["meshes"][node["mesh"]]["primitives"]:
            name = document["materials"][primitive["material"]]["name"].split(" #")[0]
            if name not in expected:
                continue
            points = list(positions(document, binary, node, primitive))
            projection = MultiPoint([(east, -south) for east, _, south in points])
            if courts:
                allowed = (
                    footprints["running-track"].buffer(-6.80)
                    if name == "Court finish"
                    else footprints["sports-field"]
                )
                if name == "Court finish" and footprints["sports-field"].intersects(
                    projection
                ):
                    raise ValueError("A hard court crosses onto the grass pitch")
            else:
                allowed = S14_MAIN.buffer(0.13) if id_ == "S14" else footprints[id_]
                base = node["extras"]["heightM"]
                if id_ == "S9":
                    # The PV supports sit on the lower, round six-level wing.
                    allowed = Point(-22.044, -283.654).buffer(8.6, quad_segs=16)
                    base = 6 * node["extras"]["floorHeightM"]
                if id_ != "S14" and min(p[1] for p in points) < base - 0.02:
                    raise ValueError(f"{id_}: a roof fitting is below its roof")
                if id_ == "S14" and box(*S14_SIGN_BOUNDS).intersects(projection):
                    raise ValueError("S14 flashing crosses the KMUTT lettering")
            if not allowed.buffer(0.012).covers(projection):
                raise ValueError(
                    f"{id_ or sport_name}: {name} exceeds its host surface"
                )
            # The large, triangulated court finishes use the shared ground mesher.
            if name != "Court finish":
                triangle_count += check_faces(
                    document,
                    binary,
                    primitive,
                    points,
                    f"{id_ or sport_name} {name}",
                    # At right-angle elbows check outward winding. The averaged
                    # radial normals intentionally bridge the adjoining tubes.
                    minimum_cosine=0.05 if name == "Goal frame" else 0.62,
                )
            found.add(name)
        if found != expected:
            raise ValueError(f"{id_ or sport_name}: missing {expected - found}")
        checked.add(id_ or sport_name)
    if checked != {*ROOF_FINISHES, sport_name}:
        raise ValueError("Aerial detail verification did not cover all records")
    print(
        f"Checked {len(ROOF_FINISHES)} building roofs, two courts, goals and {triangle_count:,} detail triangles"
    )


if __name__ == "__main__":
    main()
