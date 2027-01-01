"""Independent checks for the oblique study and its evidence labels."""

import csv
import json
import sys
import unittest
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

from shapely import Point, Polygon, union_all

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from entries import ENTRIES, select_entry_wall
from facades import solid
from geometry import Surface, load_footprints
from oblique_studies import exposed_storey, party_heights, section, studied_roof
from view_guide import load_index, source_cell
from wall import Wall


class ObliqueStudiesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((ROOT / "data/kmutt-bangmod.geojson").read_bytes())
        cls.features, _ = load_footprints(data)
        cls.outlines = {k: p for k, _, p in cls.features}

    def test_hip_planes_cover_seat_without_overlap(self):
        s = defaultdict(Surface)
        p = self.outlines["N1"]
        self.assertTrue(studied_roof("N1", p, 8, s, solid))
        clay = s["clay"]
        faces = [
            Polygon(
                [
                    (clay.positions[j][0], -clay.positions[j][2])
                    for j in clay.indices[i : i + 3]
                ]
            )
            for i in range(0, len(clay.indices), 3)
        ]
        self.assertEqual(len(faces), 10)
        self.assertTrue(all(normal[1] > 0 for normal in clay.normals))
        seat = p.buffer(-0.62, join_style="mitre")
        self.assertLess(union_all(faces).symmetric_difference(seat).area, 1e-6)
        self.assertAlmostEqual(sum(f.area for f in faces), seat.area, places=6)
        self.assertGreater(len(s["valley"].indices), 0)

    def test_only_coincident_walls_and_lower_floors_are_suppressed(self):
        contacts = party_heights(self.features)
        for a, b in contacts:
            self.assertIn((b, a), contacts)

        def shared(k):
            return [
                (Wall(a, b), contacts[b, a])
                for a, b in pairwise(self.outlines[k].exterior.coords)
                if (b, a) in contacts
            ]

        south, h = shared("S4-4-floors")[0]
        self.assertGreater(south.normal[2], 0.99)
        self.assertEqual(exposed_storey(h, 3.6, 0, 4), 4)
        self.assertEqual(len(shared("S8")), 2)
        for _, h in shared("S8"):
            self.assertAlmostEqual(h, 10.8)
            self.assertEqual(exposed_storey(h, 3.8, 0, 5), 3)
        self.assertEqual(shared("S10"), [])
        self.assertEqual(exposed_storey(0, 3.6, 3, 11), 3)

    def test_roofs_stay_on_their_blocks(self):
        for code in ("N1", "S1", "S7", "S10"):
            surfaces = defaultdict(Surface)
            p = self.outlines[code]
            self.assertTrue(studied_roof(code, p, 8, surfaces, solid))
            allowed = p.buffer(0.001)
            for key, mesh in surfaces.items():
                for x, y, z in mesh.positions:
                    self.assertTrue(allowed.contains(Point(x, -z)), (code, key))
                    self.assertGreaterEqual(y, 8)
        self.assertFalse(studied_roof("N8", self.outlines["N8"], 5, {}, solid))

    def test_orientations(self):
        def entry(code):
            return Wall(
                *select_entry_wall(
                    self.outlines[code],
                    self.outlines[ENTRIES[code].target].representative_point(),
                    mapped_approach=False,
                )
            )

        self.assertGreater(entry("S10").normal[2], 0.95)
        self.assertLess(entry("S7").normal[0], -0.85)
        self.assertIsNone(section("N1", entry("N1")))
        self.assertEqual(section("N1", Wall((128, -12), (160, -11))), "courtyard")
        self.assertIsNone(section("S6", Wall((0, 0), (80, 0))))

    def test_audit_covers_original_gaps_without_treating_blocked_views_as_photos(self):
        with (ROOT / "data/view-audit.csv").open(encoding="utf8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        registry = load_index("exterior-views.csv", "featureId")
        tour = json.loads((ROOT / "references/tour.json").read_bytes())
        context = {b["featureId"]: set(b["contextCameras"]) for b in tour["buildings"]}
        checks = {(r["featureId"], r["aspect"]): r for r in rows}
        self.assertEqual(len(checks), len(rows))
        self.assertEqual({k for k, a in checks if a == "roof"}, {"N1", "S7", "S10"})
        self.assertEqual(sum(a == "rear" for k, a in checks), 30)
        for (code, aspect), row in checks.items():
            self.assertTrue(set(map(int, row["cameras"].split())) <= context[code])
            token = registry[code][aspect]
            if row["status"] in ("shared", "missing"):
                self.assertNotIn("href", source_cell(token, {}))
            elif row["status"] == "partial":
                self.assertTrue(all(s.startswith("~") for s in token.split()))
            else:
                self.assertEqual(row["status"], "visible")
                self.assertTrue(any(not s.startswith("~") for s in token.split()))
