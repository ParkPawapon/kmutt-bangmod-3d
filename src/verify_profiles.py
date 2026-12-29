"""Check the new exterior faces and roof clearances in the exported master."""

from collections import defaultdict

from shapely.geometry import MultiPoint

from elevation_profiles import SECTIONS
from verify_aerial_details import check_faces
from verify_web_model import positions, read

PALE = "Sheet metal roof pale"
PLINTH = "Illustrative service plinth"
FINISHES = {
    "Elevation profile",
    "Crown lattice",
    "Ground cover planting",
    "Learning Garden frames",
    "Garden footings",
    PALE,
    "Sheet metal roof weathered",
}
OVERRUNS = {
    "N17",
    "N20",
    "S4-8-floors",
    "S4-11-floors",
    "S5",
    "S6",
    "S9",
    "S11",
    "S12",
    "S13",
}


def main():
    doc, binary = read("detail")
    profiles = set()
    clearances = {}
    finishes = defaultdict(set)
    total = 0
    for node in doc["nodes"]:
        code = node.get("extras", {}).get("featureId")
        if "mesh" not in node or not code and node["name"] != "Learning Garden frames":
            continue
        if (
            code
            and node["extras"].get("viewRecord") != f"data/exterior-views.csv#{code}"
        ):
            raise ValueError(f"{code}: missing exterior register key")
        roof = defaultdict(list)
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            material = doc["materials"][primitive["material"]]["name"]
            name = material.split(" #")[0]
            if name not in FINISHES and name != PLINTH:
                continue
            points = list(positions(doc, binary, node, primitive))
            if name == "Elevation profile":
                if material != f"{name} #{SECTIONS[code][1]}":
                    raise ValueError(f"{code}: unexpected elevation finish")
                profiles.add(code)
            if name in FINISHES:
                total += check_faces(
                    doc, binary, primitive, points, f"{code or node['name']} {name}"
                )
                finishes[name].add(code)
            if name in {PALE, PLINTH}:
                roof[name].extend((x, -z) for x, _, z in points)
        if code in OVERRUNS:
            if not roof[PALE] or not roof[PLINTH]:
                raise ValueError(f"{code}: missing roof overrun or service equipment")
            cap, bank = (MultiPoint(roof[k]).convex_hull for k in (PALE, PLINTH))
            clearances[code] = cap.distance(bank)
            if clearances[code] <= 0.6:
                raise ValueError(f"{code}: service equipment too close to overrun")
    if profiles != SECTIONS.keys() or clearances.keys() != OVERRUNS:
        raise ValueError("Incomplete exterior or roof coverage")
    if (
        finishes.keys() != FINISHES
        or finishes["Crown lattice"] != {"N2"}
        or not {"N2", "N16", "S4-8-floors", "S4-11-floors"}
        <= finishes["Ground cover planting"]
    ):
        raise ValueError("Missing landmark features")
    print(
        f"Verified {len(profiles)} profiles and {total:,} faces. Smallest of {len(clearances)} roof clearances: {min(clearances.values()):.2f} m"
    )


if __name__ == "__main__":
    main()
