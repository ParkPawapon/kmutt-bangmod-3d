"""Small offline checks for packaging and documentation boundaries."""

import tempfile
import unittest
from pathlib import Path

from compression import zstd

from check import check_link, check_source_url, photo_file, read_scene


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.page = self.root / "references" / "README.md"
        self.page.parent.mkdir()
        self.page.touch()

    def test_local_link_with_spaces_and_fragment(self):
        (self.root / "Data notes.md").touch()
        check_link(self.root, self.page, "../Data%20notes.md#height")
        check_link(self.root, self.page, "#credits")

    def test_only_https_or_local_document_links(self):
        for value in (
            "file:///notes",
            "//example.org/file",
            "http://example.org",
            "https://",
            "https://name@example.org/",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_link(self.root, self.page, value)
        check_source_url("https://www.kmutt.ac.th/virtual/bangmod/#media-index=105")

    def test_document_must_exist_inside_the_project(self):
        for value in (
            "missing.md",
            "../../outside.md",
            "..%2F..%2Fnotes",
            "%2F%2Fserver/share",
            r"..\notes",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_link(self.root, self.page, value)

    def test_references_use_plain_jpeg_filenames(self):
        (self.root / "North 1.jpg").touch()
        self.assertEqual(
            photo_file(self.root, "North 1.jpg"), self.root / "North 1.jpg"
        )
        for name in (
            "",
            "N1.txt",
            "../N1.jpg",
            r"C:\N1.jpg",
            "N1:extra.jpg",
            "missing.jpg",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                photo_file(self.root, name)

    def test_scene_expansion_limit_applies_across_frames(self):
        scene = self.root / "campus.blend"
        scene.write_bytes(zstd.compress(b"BLENDER") + zstd.compress(b"data"))
        self.assertEqual(read_scene(scene, limit=11), b"BLENDERdata")
        with self.assertRaisesRegex(ValueError, "size limit"):
            read_scene(scene, limit=10)


if __name__ == "__main__":
    unittest.main()
