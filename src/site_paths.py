"""Reserve mapped ground clearance for entry steps, columns and signs."""

from itertools import pairwise

from shapely import union_all
from shapely.geometry import LineString, Point

from geometry import local_projection

OPEN = {"yes", "designated", "permissive", "official"}
RESTRICTED = {"no", "private", "destination", "customers", "permit"}


def walking_allowed(tags):
    if (
        tags.get("locked") == "yes"
        or tags.get("indoor") == "yes"
        or tags.get("tunnel") not in (None, "no")
    ):
        return False
    if tags.get("foot:conditional") or tags.get("access:conditional"):
        return False
    if "foot" in tags:
        return tags["foot"] in OPEN
    return tags.get("access") not in RESTRICTED


def path_lines(source, snapshot, footprints, campus):
    project, _ = local_projection(
        snapshot["metadata"]["originWgs84"], snapshot["metadata"]["projectedCrs"]
    )
    raw_nodes = source["nodes"]
    nodes = {
        key: project(Point(value["lon"], value["lat"]))
        for key, value in raw_nodes.items()
    }
    obstacles = union_all(
        [
            geom
            for _, props, geom in footprints
            if props["kind"] in {"building", "water"}
        ]
    )
    campus_tolerance = campus.buffer(0.3)
    paths = []
    for way in source["ways"]:
        tags = way["tags"]
        if not walking_allowed(tags):
            continue
        for start, end in pairwise(map(str, way["nodes"])):
            if not all(walking_allowed(raw_nodes[key]["tags"]) for key in (start, end)):
                continue
            segment = LineString([nodes[start], nodes[end]])
            if segment.length < 0.1 or not campus_tolerance.covers(segment):
                continue
            # Small slivers at a mapped building entrance are due to footprint alignment.
            if segment.intersection(obstacles).length > 0.3:
                continue
            # Keep the same centimetre grid as the source model.
            paths.append(
                LineString([(round(x, 2), round(y, 2)) for x, y in segment.coords])
            )
    return union_all(paths)
