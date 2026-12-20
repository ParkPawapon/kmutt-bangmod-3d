"""Exercise the actual published GLBs and the per-building export."""

import json
import struct
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from export_buildings import export, payload
from verify_web_model import read


def decode(path):
    data = path.read_bytes()
    end = 20 + struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:end]), data[end + 8 :]


class CampusAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.data = read("detail")
        cls.records = {
            n["extras"]["featureId"]: n
            for n in cls.source["nodes"]
            if "featureId" in n.get("extras", {})
        }

    def test_textures_and_pane_coordinates(self):
        web, raw = read("web")
        self.assertEqual(web["materials"], self.source["materials"])
        self.assertEqual(len(web["images"]), 14)
        for first, second in zip(self.source["images"], web["images"], strict=True):
            data = payload(web, raw, second["bufferView"])
            self.assertEqual(data, payload(self.source, self.data, first["bufferView"]))
            with Image.open(BytesIO(data), formats=("PNG",)) as tile:
                if second["name"] == "leaf":
                    self.assertEqual(tile.getchannel("A").getextrema(), (0, 255))
                tile.load()
        for mesh in web["meshes"]:
            for part in mesh["primitives"]:
                mat = web["materials"][part["material"]]["pbrMetallicRoughness"]
                if "baseColorTexture" not in mat:
                    continue
                attr = part["attributes"]
                uv = web["accessors"][attr["TEXCOORD_0"]]
                self.assertEqual(
                    uv["count"], web["accessors"][attr["POSITION"]]["count"]
                )
                values = np.frombuffer(payload(web, raw, uv["bufferView"]), dtype="<f4")
                self.assertTrue(np.isfinite(values).all())

    def test_planting_and_inferred_features(self):
        trees = [n for n in self.source["nodes"] if n["name"].startswith("Tree ")]
        self.assertEqual(len({n["mesh"] for n in trees}), 8)
        self.assertEqual(sum(n["extras"]["placement"] == "OSM" for n in trees), 1)
        self.assertGreater(len(trees), 350)
        for tree in trees:
            self.assertIn(tree["extras"]["placement"], ("illustrative", "OSM"))
        for n in self.source["nodes"]:
            if n["name"] in ("Site furniture", "Pond edging", "Drive paint"):
                self.assertIn("Illustrative", n["extras"]["placement"])

    def test_independent_buildings_reassemble(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            export(folder, set())
            manifest = json.loads((folder / "placements.json").read_bytes())
            self.assertEqual(len(manifest["buildings"]), 39)
            for row in manifest["buildings"]:
                doc, data = decode(folder / row["file"])
                key = row["featureId"]
                original = self.source["meshes"][self.records[key]["mesh"]]
                self.assertNotIn("extensionsRequired", doc)
                self.assertEqual(doc["nodes"][0]["extras"]["featureId"], key)
                self.assertEqual(len(doc["meshes"]), 1)
                self.assertTrue(
                    all("uri" not in entry for entry in doc["images"] + doc["buffers"])
                )
                for old, new in zip(
                    original["primitives"], doc["meshes"][0]["primitives"], strict=True
                ):
                    src = self.source["accessors"][old["attributes"]["POSITION"]]
                    dst = doc["accessors"][new["attributes"]["POSITION"]]
                    a = np.frombuffer(
                        payload(self.source, self.data, src["bufferView"]), dtype="<f4"
                    ).reshape(-1, 3)
                    b = np.frombuffer(
                        payload(doc, data, dst["bufferView"]), dtype="<f4"
                    ).reshape(-1, 3)
                    self.assertLessEqual(
                        np.abs(b + row["campusTranslationM"] - a).max(), 1e-5
                    )
                    self.assertEqual(
                        self.source["materials"][old["material"]]["name"],
                        doc["materials"][new["material"]]["name"],
                    )

    def test_reject_unknown_ids_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                export(Path(tmp), {"../N16", "N16"})
            self.assertEqual(list(Path(tmp).iterdir()), [])
