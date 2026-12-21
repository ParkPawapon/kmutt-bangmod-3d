"""Guard against evidence gaps being mistaken for photographs."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from view_guide import generate, link, source_cell


class ViewGuideTests(unittest.TestCase):
    def test_views_and_coverage(self):
        html = generate()
        self.assertEqual(html.count("<article "), 39)
        self.assertEqual(html.count("<figure>"), 195)
        self.assertIn("No clear view", html)
        self.assertNotIn("<script", html)

    def test_partial_is_explicit_and_unknown_cameras_fail(self):
        sources = {"A": ("https://bgm.kmutt.ac.th/", "Directory", "Building & grounds")}
        self.assertIn("partial", source_cell("~A", sources))
        self.assertIn("&amp;", source_cell("A", sources))
        self.assertNotIn("href", source_cell("missing", sources))
        with self.assertRaises(ValueError):
            source_cell("V999", sources)

    def test_source_origins(self):
        for url in (
            "javascript:void(0)",
            "https://notkmutt.ac.th/",
            "https://kmutt.ac.th@example.org",
            "file:///local",
            "https://outside.org\\@bgm.kmutt.ac.th/",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                link(url, "label", "caption")
