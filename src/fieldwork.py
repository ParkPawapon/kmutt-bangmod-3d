"""Generate candidate ground viewpoints on mapped pedestrian paths.

A plan sightline is a geometric filter. It cannot establish access, tree cover,
current construction or a usable photograph. No observations are inferred here.
"""

import argparse
import csv
import io
import json
from math import atan2, degrees, hypot

from pyproj import Transformer
from shapely import prepare, union_all
from shapely.geometry import LineString, Point

from build import DATA, PREFIX
from geometry import load_footprints
from site_paths import path_lines

DIRECTIONS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
PLAN = DATA / "field-views.csv"
COLUMNS = [
    "featureId",
    "sector",
    "status",
    "longitude",
    "latitude",
    "bearingGridDeg",
    "distanceToWallM",
    "targetEastM",
    "targetNorthM",
    "targetUpM",
    "angleToModelHeightDeg",
]


def candidates(snapshot, features):
    walking = json.loads((DATA / "walking-network.json").read_bytes())
    walking["ways"] = [
        way
        for way in walking["ways"]
        if way["tags"].get("highway") in {"footway", "pedestrian", "path"}
        and way["tags"].get("access") not in {"private", "customers", "no"}
    ]
    campus = next(p for key, _, p in features if key == "campus")
    paths = path_lines(walking, snapshot, features, campus)
    points = set()
    for line in getattr(paths, "geoms", [paths]):
        if line.is_empty:
            continue
        for i in range(1 + int(line.length / 2)):
            p = line.interpolate(i * 2)
            points.add((round(p.x, 3), round(p.y, 3)))
    return sorted(points)


def views():
    snapshot = json.loads((DATA / f"{PREFIX}.geojson").read_bytes())
    features, origin = load_footprints(snapshot)
    convert = Transformer.from_crs(
        snapshot["metadata"]["projectedCrs"], "EPSG:4326", always_xy=True
    )
    shots = candidates(snapshot, features)
    blocks = [(k, a, p) for k, a, p in features if a["kind"] == "building"]
    opaque = union_all([p for _, _, p in blocks])
    avoid = union_all([p for _, a, p in features if a["kind"] in {"building", "water"}])
    # Allow room to stand and keep the rounded WGS84 coordinates off walls.
    avoid = avoid.buffer(0.60)
    prepare(opaque)
    prepare(avoid)
    shots = [xy for xy in shots if not avoid.covers(Point(xy))]
    for k, a, p in blocks:
        # Shoot towards a representative interior point. Stop at the first
        # visible wall on that ray, including separate wings of a building.
        cx, cy = p.representative_point().coords[0]
        best = {}
        for x, y in shots:
            dx, dy = x - cx, y - cy
            if hypot(dx, dy) > 130:
                continue
            bearing = degrees(atan2(dx, dy)) % 360
            idx = round(bearing / 45)
            sector = DIRECTIONS[idx % 8]
            ray = LineString([(x, y), (cx, cy)])
            d = Point(x, y).distance(ray.intersection(p))
            if not 4 <= d <= 80:
                continue
            short = LineString([(x, y), ray.interpolate(d - 0.01).coords[0]])
            if opaque.intersects(short):
                continue
            angle = degrees(atan2(a["heightM"] - 1.6, d))
            cost = abs(bearing - idx * 45) + 0.45 * abs(angle - 34) + d * 0.09
            if sector in best and best[sector][0] <= cost:
                continue
            lon, lat = convert.transform(x + origin[0], y + origin[1])
            target = ray.interpolate(d)
            best[sector] = (
                cost,
                [
                    "candidate",
                    round(lon, 7),
                    round(lat, 7),
                    round((bearing + 180) % 360, 1) % 360,
                    round(d, 2),
                    round(target.x, 3),
                    round(target.y, 3),
                    round(a["heightM"] / 2, 2),
                    round(angle, 1),
                ],
            )
        for s in DIRECTIONS:
            yield [
                k,
                s,
                *(
                    best[s][1]
                    if s in best
                    else ["field check"] + [""] * (len(COLUMNS) - 3)
                ),
            ]


def generate():
    rows = list(views())
    result = io.StringIO()
    writer = csv.writer(result, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(rows)
    print(
        f"{sum(row[2] == 'candidate' for row in rows)} candidate views in {len(rows)} building sectors"
    )
    return result.getvalue().encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    result = generate()
    if parser.parse_args().check:
        if result != PLAN.read_bytes():
            parser.exit(1, "Refresh data/field-views.csv\n")
    else:
        PLAN.write_bytes(result)
