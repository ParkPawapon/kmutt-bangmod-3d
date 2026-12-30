"""Synthetic cameras exercise the fit independently of the campus estimates."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from photo_control import measure


def view(x):
    # A synthetic point at (1, 2, 10). The cameras look along +Z.
    return {
        "image": f"camera-{x}",
        "imageSize": [1280, 960],
        "projection": [[800, 0, 640, -800 * x], [0, 800, 480, 0], [0, 0, 1, 0]],
        "pixel": [640 + 80 * (1 - x), 640],
    }


class PhotoControl(unittest.TestCase):
    def setUp(self):
        self.data = {
            "featureId": "N10",
            "fit": [view(0), view(2)],
            "check": view(3),
            "modelENUmetres": [1.1, 2, 9.6],
        }

    def test_point_and_signed_model_difference(self):
        self.data["check"]["pixel"][0] += 1.5
        fit = measure(self.data, 2)
        self.assertEqual(fit["localENUmetres"], [1, 2, 10])
        self.assertEqual(fit["observedMinusModelM"], [-0.1, 0, 0.4])
        self.assertEqual(fit["reprojectionPixels"]["camera-3"], 1.5)
        with self.assertRaisesRegex(ValueError, "camera-3 reprojection"):
            measure(self.data, 1)

    def test_duplicate_check_and_parallel_rays(self):
        self.data["check"] = dict(view(2), image="copied")
        with self.assertRaisesRegex(ValueError, "centre"):
            measure(self.data, 2)
        self.data["check"] = view(3)
        self.data["fit"][1]["pixel"] = view(0)["pixel"]
        with self.assertRaisesRegex(ValueError, "parallax"):
            measure(self.data, 2)

    def test_unknown_id_invalid_pixel_and_negative_depth(self):
        for changes in (
            {"featureId": "N404"},
            {"check": dict(view(3), pixel=[1300, 240])},
            {"fit": [view(0)]},
            {"check": dict(view(3), image="camera-0")},
            {"check": dict(view(3), projection=[[0] * 4] * 3)},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                measure({**self.data, **changes}, 2)
        self.data["fit"][1]["pixel"] = [880, 640]
        with self.assertRaisesRegex(ValueError, "behind"):
            measure(self.data, 2)
