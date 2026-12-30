"""Check the offline asset pipeline independently of the published GLBs."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import raster
from leaf import leaf_spray
from signs import lettering_png, shape_line, sign_font, sign_layout


class RasterAssets(unittest.TestCase):
    def test_tiles_round_trip_without_changing_channels(self):
        gray = np.arange(256, dtype=np.uint8).reshape(16, 16)
        rgb = np.stack((gray, gray.T, 255 - gray), axis=2)
        for pixels in (gray, rgb, rgb[:, ::-1]):
            data = raster.png(pixels)
            actual = raster.decode(data, "PNG", expected=(16, 16))
            expected = pixels
            if pixels.ndim == 2:
                expected = np.repeat(gray[:, :, None], 3, axis=2)
            np.testing.assert_array_equal(actual[:, :, :3], expected)
            self.assertTrue((actual[:, :, 3] == 255).all())

    def test_wrong_container_truncation_and_size_are_rejected(self):
        data = raster.png(np.arange(24, dtype=np.uint8).reshape(4, 6))
        for kind, blob in (
            ("JPEG", data),
            ("WEBP", data),
            ("PNG", data[:-1]),
            ("PNG", b""),
            ("GIF", data),
        ):
            with (
                self.subTest(kind=kind, length=len(blob)),
                self.assertRaises(ValueError),
            ):
                raster.decode(blob, kind)
        with self.assertRaisesRegex(ValueError, "Expected"):
            raster.decode(data, "PNG", (4, 6))
        with (
            patch.object(raster, "MAX_PIXELS", 23),
            patch.object(raster.np, "empty", side_effect=AssertionError),
            self.assertRaisesRegex(ValueError, "pixel limits"),
        ):
            raster.decode(data, "PNG")
        with (
            patch.object(raster, "MAX_BYTES", 16),
            self.assertRaisesRegex(ValueError, "byte limit"),
        ):
            raster.read_image(Path(__file__))

    def test_shaped_text_stays_inside_assigned_cells(self):
        size, cells = sign_layout()
        rgba = raster.decode(lettering_png(size, cells), "PNG", size)
        alpha = rgba[:, :, 3]
        for sign, x, y, w, h in cells:
            with self.subTest(text=sign.lines):
                cell = alpha[y : y + h, x : x + w]
                self.assertTrue(cell.any())
                self.assertFalse(cell[[0, -1], :].any())
                self.assertFalse(cell[:, [0, -1]].any())
        with self.assertRaisesRegex(ValueError, "Missing sign glyph"):
            shape_line(chr(0x10FFFF), sign_font("Outfit.ttf"))

    def test_thai_marks_are_shaped(self):
        fonts = sign_font("NotoSansThai.ttf")
        text = "สำนัก"
        (run,) = shape_line(text, fonts)
        self.assertNotEqual(list(run.fGlyphIndices), fonts[0].textToGlyphs(text))

    def test_editable_foliage_retains_transparent_gaps(self):
        image = raster.decode(leaf_spray(), "PNG", (512, 512))
        self.assertEqual((image[:, :, 3].min(), image[:, :, 3].max()), (0, 255))
