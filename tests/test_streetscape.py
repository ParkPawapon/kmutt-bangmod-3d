"""Validate distributed meshes, pedestrian sightlines and daylight coordinates."""

import csv
import json
import sys
import unittest
from datetime import timezone
from math import degrees
from pathlib import Path

from shapely import union_all
from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "blender")]
from solar import DAYLIGHT, direction

from build import DATA, PREFIX
from build_detail import exterior_clearances
from entries import ENTRIES, select_entry_wall
from fieldwork import DIRECTIONS, PLAN
from geometry import load_footprints, local_projection
from verify_aerial_details import check_faces
from verify_web_model import positions, read
from wall import Wall


def buildings(doc):
    return {
        n["extras"]["featureId"]: n
        for n in doc["nodes"]
        if n.get("extras", {}).get("kind") == "building"
    }


class StreetStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.binary = read("detail")
        cls.blocks = buildings(cls.doc)
        cls.source = json.loads((DATA / f"{PREFIX}.geojson").read_bytes())
        cls.features, _ = load_footprints(cls.source)
        cls.shapes = {k: p for k, _, p in cls.features}

    def test_detail_surfaces(self):
        ids = set()
        heights = {}
        roles = {
            "Folded perimeter trim",
            "Recessed shadow joint",
            "Honed stair edge",
            "Planter masonry",
            "Courtyard leaves",
        }
        for key, node in self.blocks.items():
            for p in self.doc["meshes"][node["mesh"]]["primitives"]:
                role = self.doc["materials"][p["material"]]["name"].split(" #")[0]
                if role not in roles:
                    continue
                points = list(positions(self.doc, self.binary, node, p))
                count = check_faces(self.doc, self.binary, p, points, f"{key} {role}")
                self.assertGreater(count, 0)
                if role == "Folded perimeter trim":
                    ids.add(key)
                if key == "N10":
                    heights[role] = {round(y, 3) for _, y, _ in points}
        self.assertEqual(ids, set(self.blocks))
        self.assertTrue({0.16, 0.32, 0.48, 0.87} <= heights["Honed stair edge"])
        self.assertEqual(heights["Planter masonry"], {0.48, 0.82})
        self.assertGreater(min(heights["Courtyard leaves"]), 0.82)

    def test_tiers_and_documented_minima(self):
        for key, minimum in (("N3", 3), ("N6", 5), ("S2-seminar", 3)):
            x = self.blocks[key]["extras"]
            self.assertEqual(x["heightBasis"], "at-least-levels")
            self.assertEqual(x["floorCount"], minimum)
        for doc, data in ((self.doc, self.binary), read("overview")):
            node = buildings(doc)["S15"]
            info = node["extras"]
            self.assertEqual((info["podiumFloors"], info["floorCount"]), (3, 5))
            self.assertEqual(info["heightBasis"], "published-levels")
            levels = {
                round(y, 2)
                for p in doc["meshes"][node["mesh"]]["primitives"]
                for _, y, _ in positions(doc, data, node, p)
            }
            self.assertTrue({12.30, 20.50} <= levels)

    def test_three_entry_clearances(self):
        walking = json.loads((DATA / "walking-network.json").read_bytes())
        air, ground, _ = exterior_clearances(
            walking, self.source, self.features, self.shapes["campus"]
        )
        for k in ("N10", "S4-3-floors", "S4-4-floors"):
            en = ENTRIES[k]
            target = self.shapes[en.target].representative_point()
            edge = Wall(
                *select_entry_wall(self.shapes[k], target, mapped_approach=False)
            )
            w = min(edge.length * 0.78, en.width)
            a = (edge.length - w) / 2
            self.assertTrue(air.covers(edge.band(a, a + w, 0.006, 0.27)), k)
            if k == "N10":
                self.assertTrue(
                    ground.covers(edge.band(a - 1.84, a + w + 4.7, 0.005, 0.96))
                )

    def test_overview_keeps_ids_and_one_coloured_primitive_per_building(self):
        doc, data = read("overview")
        self.assertLess(len(data), len(self.binary) / 3)
        self.assertFalse(doc.get("images"))
        blocks = buildings(doc)
        self.assertEqual(len(blocks), 39)
        self.assertEqual(list(blocks), list(self.blocks))
        for key, node in blocks.items():
            self.assertEqual(
                node["extras"]["heightM"], self.blocks[key]["extras"]["heightM"]
            )
            (primitive,) = doc["meshes"][node["mesh"]]["primitives"]
            attrs = primitive["attributes"]
            colors = doc["accessors"][attrs["COLOR_0"]]
            self.assertTrue(colors["normalized"])
            self.assertEqual(
                colors["count"], doc["accessors"][attrs["POSITION"]]["count"]
            )
        (trees,) = [n for n in doc["nodes"] if n["name"] == "Campus trees"]
        self.assertEqual(trees["extras"]["count"], 412)

    def test_candidate_sightlines_end_at_their_own_walls(self):
        meta = self.source["metadata"]
        project, _ = local_projection(meta["originWgs84"], meta["projectedCrs"])
        opaque = union_all([self.shapes[k] for k in self.blocks])
        with PLAN.open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 39 * 8)
        self.assertEqual(
            {(r["featureId"], r["sector"]) for r in rows},
            {(k, s) for k in self.blocks for s in DIRECTIONS},
        )
        self.assertTrue(any(r["status"] == "candidate" for r in rows))
        for r in rows:
            if r["status"] == "field check":
                self.assertFalse(any(list(r.values())[3:]))
                continue
            self.assertEqual(r["status"], "candidate")
            p = project(Point(float(r["longitude"]), float(r["latitude"])))
            q = Point(float(r["targetEastM"]), float(r["targetNorthM"]))
            line = LineString([p, q])
            self.assertAlmostEqual(line.length, float(r["distanceToWallM"]), delta=0.02)
            self.assertLess(q.distance(self.shapes[r["featureId"]].boundary), 0.002)
            self.assertFalse(
                opaque.intersects(LineString([p, line.interpolate(-0.03)]))
            )

    def test_morning_sky_faces_southeast_in_grid_coordinates(self):
        origin = self.source["metadata"]["originWgs84"]
        elevation, rotation = direction(DAYLIGHT, *origin)
        self.assertTrue(30 < degrees(elevation) < 50)
        self.assertTrue(180 < degrees(rotation) < 270)
        self.assertEqual(
            (elevation, rotation), direction(DAYLIGHT.astimezone(timezone.utc), *origin)
        )
        with self.assertRaises(ValueError):
            direction(DAYLIGHT.replace(tzinfo=None), *origin)
