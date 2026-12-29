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
from material_maps import RELIEF
from verify_web_model import read


def decode(path):
    data = path.read_bytes()
    end = 20 + struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:end]), data[end + 8 :]


def texture_names(doc, material):
    pbr = material["pbrMetallicRoughness"]
    return tuple(
        doc["images"][doc["textures"][slot["index"]]["source"]]["name"]
        if slot
        else None
        for slot in (
            pbr.get("baseColorTexture"),
            material.get("normalTexture"),
            pbr.get("metallicRoughnessTexture"),
        )
    )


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
        names = {image["name"] for image in web["images"]}
        self.assertEqual(len(web["images"]), len(names))
        self.assertEqual(
            names,
            {
                "Bangmod lettering",
                "leaf",
                "pitch",
                "grass",
                "timber",
                "asphalt",
                "water",
            }
            | {kind + suffix for kind in RELIEF for suffix in ("", "-normal", "-mr")},
        )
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

    def test_pbr_texture_channels_and_tangent_frames(self):
        for doc, data in ((self.source, self.data), read("web")):
            covered = set()
            for mesh in doc["meshes"]:
                for primitive in mesh["primitives"]:
                    material = doc["materials"][primitive["material"]]
                    attributes = primitive["attributes"]
                    if "normalTexture" not in material:
                        self.assertNotIn("TANGENT", attributes)
                        continue
                    name, normal, mr = texture_names(doc, material)
                    self.assertEqual((normal, mr), (name + "-normal", name + "-mr"))
                    self.assertEqual(material["normalTexture"]["scale"], RELIEF[name])
                    covered.add(name)
                    n, t = (
                        np.frombuffer(
                            payload(
                                doc,
                                data,
                                doc["accessors"][attributes[key]]["bufferView"],
                            ),
                            dtype="i1",
                        )
                        .reshape(-1, 4)
                        .astype(float)
                        / 127
                        for key in ("NORMAL", "TANGENT")
                    )
                    self.assertTrue(np.all(abs(t[:, 3]) == 1))
                    self.assertLess(
                        np.max(np.abs(np.linalg.norm(t[:, :3], axis=1) - 1)), 0.008
                    )
                    self.assertLess(
                        np.abs((n[:, :3] * t[:, :3]).sum(axis=1)).max(), 0.012
                    )
            self.assertEqual(covered, set(RELIEF))

    def test_entry_glass_and_roof_assemblies(self):
        roles = {}
        for key, node in self.records.items():
            mats = [
                self.source["materials"][p["material"]]
                for p in self.source["meshes"][node["mesh"]]["primitives"]
            ]
            for mat in mats:
                name = mat["name"].split(" #")[0]
                roles.setdefault(name, set()).add(key)
                if name == "Vision glass":
                    self.assertEqual(mat["alphaMode"], "BLEND")
                    self.assertTrue(
                        0 < mat["pbrMetallicRoughness"]["baseColorFactor"][3] < 1
                    )
        self.assertEqual(
            roles["Glazing"], set(self.records) - {"N8", "N14", "S2-parking"}
        )
        self.assertEqual(roles["Glazing"], roles["Vision glass"])
        self.assertEqual(roles["Vision glass"], roles["Window lining"])
        self.assertEqual(roles["Brushed door hardware"], roles["Entrance door frame"])
        self.assertEqual(roles["Deck cylinders"], {"S9"})
        self.assertEqual(roles["Terrace pipe"], {"S9"})

    def test_credited_signs_match_the_exported_panels(self):
        signs = 0
        for key, node in self.records.items():
            parts = self.source["meshes"][node["mesh"]]["primitives"]
            panels = [
                p
                for p in parts
                if self.source["materials"][p["material"]]["name"]
                == "Bangmod sign lettering"
            ]
            entries = node["extras"].get("signage", [])
            self.assertEqual(len(entries), len(panels), key)
            for entry in entries:
                self.assertTrue(all(s.strip() for s in entry["lines"]))
                self.assertTrue(entry["source"].startswith("https://"))
            signs += len(entries)
        self.assertEqual(signs, 51)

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
                    self.assertEqual(
                        texture_names(
                            self.source, self.source["materials"][old["material"]]
                        ),
                        texture_names(doc, doc["materials"][new["material"]]),
                    )
                    if "TANGENT" in old["attributes"]:
                        tangent = doc["accessors"][new["attributes"]["TANGENT"]]
                        self.assertEqual(
                            (tangent["componentType"], tangent["type"]), (5126, "VEC4")
                        )
                        values = np.frombuffer(
                            payload(doc, data, tangent["bufferView"]), dtype="<f4"
                        ).reshape(-1, 4)
                        np.testing.assert_allclose(
                            np.linalg.norm(values[:, :3], axis=1), 1, atol=1e-6
                        )
                        self.assertTrue(np.all(abs(values[:, 3]) == 1))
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
