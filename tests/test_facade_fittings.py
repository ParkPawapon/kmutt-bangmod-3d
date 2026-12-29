"""Guard the dimensions that cannot be inferred from a rendered thumbnail."""

import sys
import unittest
from collections import defaultdict
from pathlib import Path

import numpy as np
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from entry_fittings import stair_rails
from geometry import Surface
from wall import Opening, Wall


class FacadeFittings(unittest.TestCase):
    def test_shades_and_backing_stay_inside_the_bay(self):
        edge = Wall((0, 0), (8, 0), lining=box(0, 0, 8, 2))
        parts = defaultdict(Surface)
        edge.infill(parts, Opening(2, 6, 1, 3, 0.2))
        front = np.array(parts["vision"].positions)
        glass = parts["glass"]
        quads = np.array(glass.indices).reshape(-1, 6)[:, [0, 1, 2, 5]]
        back = np.array(glass.positions)[quads]
        np.testing.assert_allclose(front[:, 2], -0.2)
        np.testing.assert_allclose(back[:, :, 2], -0.9)
        # From an oblique viewpoint the back wall must continue behind each mullion.
        self.assertGreater(len(back), 1)
        np.testing.assert_allclose(back[:-1, 1], back[1:, 0])
        for role in ("liner", "frit"):
            self.assertTrue(parts[role].indices)
            self.assertTrue(
                all(-0.90 <= z <= -0.2 for _, _, z in parts[role].positions)
            )

    def test_shallow_corner_and_courtyard_keep_flat_backing(self):
        wall = box(0, 0, 8, 2)
        cases = [
            (wall, Opening(0.02, 3, 1, 3, 0.15)),
            (wall, Opening(2, 6, 1, 3, 0)),
            (wall, Opening(2, 6, 9, 11, 0.15)),
            (wall.difference(box(3, 0.4, 5, 1.8)), Opening(2, 6, 1, 3, 0.15)),
        ]
        for outline, opening in cases:
            with self.subTest(opening=opening):
                edge = Wall((0, 0), (8, 0), lining=outline)
                parts = defaultdict(Surface)
                edge.infill(parts, opening)
                self.assertNotIn("vision", parts)
                self.assertNotIn("liner", parts)
                self.assertTrue(parts["glass"].indices)

    def test_rails_follow_treads_and_leave_a_central_passage(self):
        edge = Wall((0, 0), (8, 0))
        parts = defaultdict(Surface)
        stair_rails(edge, parts, 2, 6, 0.68, 4, 0.32)
        x, y, z = np.array(parts["hardware"].positions).T
        self.assertTrue(np.all(abs(x - 4) > 1.4))
        self.assertGreater(z.min(), 0)
        self.assertLess(z.max(), 1.28)
        self.assertAlmostEqual(y.min(), 0.17)
        self.assertAlmostEqual(y[z < 0.5].min(), 0.68)
        small = defaultdict(Surface)
        stair_rails(edge, small, 2, 4, 0.68, 4, 0.32)
        stair_rails(edge, small, 2, 6, 0.17, 1, 0.32)
        self.assertFalse(small)
