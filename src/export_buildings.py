"""Extract portable, origin-centred campus objects from the detailed GLB."""

import argparse
import json
import re
from copy import deepcopy
from pathlib import Path

import numpy as np

from glb import Glb
from verify_web_model import read


def payload(doc, binary, view_id):
    view = doc["bufferViews"][view_id]
    start = view.get("byteOffset", 0)
    return binary[start : start + view["byteLength"]]


def building(doc, binary, node):
    """Rebase at grade. Keep shared textures once, and expand signed unit normals."""
    if any(k in node for k in ("matrix", "translation", "scale", "rotation")):
        raise ValueError("Expected the float32 master in campus coordinates")
    source = doc["meshes"][node["mesh"]]["primitives"]
    positions = [doc["accessors"][p["attributes"]["POSITION"]] for p in source]
    center = (
        np.min([a["min"] for a in positions], axis=0)
        + np.max([a["max"] for a in positions], axis=0)
    ) / 2
    center[1] = 0
    origin = center.tolist()
    out = Glb(doc["asset"]["copyright"])
    out.doc.update(images=[], textures=[])
    materials = {}

    def material(i):
        if i not in materials:
            definition = deepcopy(doc["materials"][i])
            materials[i] = out.append("materials", definition)
            pbr = definition["pbrMetallicRoughness"]
            for slot in (
                pbr.get("baseColorTexture"),
                pbr.get("metallicRoughnessTexture"),
                definition.get("normalTexture"),
            ):
                if slot is None:
                    continue
                image = doc["images"][doc["textures"][slot["index"]]["source"]]
                slot["index"] = out.image_texture(
                    image["name"],
                    payload(doc, binary, image["bufferView"]),
                )
        return materials[i]

    def attribute(i, semantic):
        acc = doc["accessors"][i]
        buf = payload(doc, binary, acc["bufferView"])
        if acc.get("byteOffset", 0) or "sparse" in acc:
            raise ValueError("Unexpected source accessor layout")
        if semantic == "TANGENT":
            if (
                acc["componentType"] != 5120
                or not acc["normalized"]
                or acc["type"] != "VEC4"
            ):
                raise ValueError("Expected signed normalized tangents")
            tangents = np.frombuffer(buf, dtype="i1").reshape(-1, 4).astype("<f4")
            tangents[:, :3] /= np.linalg.norm(tangents[:, :3], axis=1, keepdims=True)
            tangents[:, 3] /= 127
            return out.accessor(tangents.tobytes(), 5126, "VEC4", 34962, len(tangents))
        if semantic == "NORMAL":
            if acc["componentType"] != 5120 or not acc["normalized"]:
                raise ValueError("Expected signed normalized bytes")
            values = np.frombuffer(buf, dtype="i1").reshape(-1, 4)[:, :3].astype("<f4")
            lengths = np.linalg.norm(values, axis=1, keepdims=True)
            if np.any(lengths == 0):
                raise ValueError("Zero-length normal")
            values /= lengths
            return out.accessor(values.tobytes(), 5126, "VEC3", 34962, len(values))
        if semantic == "POSITION":
            points = np.frombuffer(buf, dtype="<f4").reshape(-1, 3)
            local = (points - center).astype("<f4")
            if np.max(np.abs(local + center - points)) > 1e-5:
                raise ValueError("Reassembly tolerance exceeded 0.01 mm")
            bounds = (local.min(axis=0).tolist(), local.max(axis=0).tolist())
            return out.accessor(
                local.tobytes(), 5126, "VEC3", 34962, len(local), bounds
            )
        if semantic not in ("TEXCOORD_0", "indices"):
            raise ValueError(f"Unexpected attribute {semantic}")
        return out.accessor(
            buf,
            acc["componentType"],
            acc["type"],
            34963 if semantic == "indices" else 34962,
            acc["count"],
        )

    primitives = [
        {
            "attributes": {k: attribute(i, k) for k, i in p["attributes"].items()},
            "indices": attribute(p["indices"], "indices"),
            "material": material(p["material"]),
        }
        for p in source
    ]
    name = node["name"]
    if not out.doc["images"]:
        del out.doc["images"], out.doc["textures"]
    out.append("meshes", {"name": name, "primitives": primitives})
    out.append(
        "nodes",
        {
            "name": name,
            "mesh": 0,
            "extras": {**node["extras"], "campusTranslationM": origin},
        },
    )
    out.append(
        "scenes",
        {
            "name": name,
            "nodes": [0],
            "extras": {"axes": "+X east, +Y up, -Z grid north", "units": "metres"},
        },
    )
    return out.encode(), origin


def export(folder, selected):
    doc, binary = read("detail")
    catalog = {}
    for node in doc["nodes"]:
        feature = node.get("extras", {}).get("featureId")
        if feature is None:
            continue
        if (
            not re.fullmatch(r"[NS][0-9]+(?:-[a-z0-9]+)*", feature)
            or feature in catalog
        ):
            raise ValueError("Invalid or duplicate building ID")
        catalog[feature] = node
    unknown = selected - catalog.keys()
    if unknown:
        raise ValueError(f"Unknown building IDs: {sorted(unknown)}")
    folder.mkdir(parents=True, exist_ok=True)
    placements = []
    for key in sorted(selected or catalog.keys()):
        data, origin = building(doc, binary, catalog[key])
        name = f"{key}.glb"
        (folder / name).write_bytes(data)
        placements.append(
            {"featureId": key, "file": name, "campusTranslationM": origin}
        )
    metadata = doc["scenes"][0]["extras"]
    manifest = {
        k: metadata[k]
        for k in (
            "axes",
            "originUtmMetres",
            "originWgs84",
            "projectedCrs",
            "attribution",
        )
    }
    manifest["buildings"] = placements
    (folder / "placements.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Exported {len(placements)} individual buildings and placements.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "ids", nargs="*", help="Optional building IDs such as N16 or S4-11-floors"
    )
    args = parser.parse_args()
    export(args.output, set(args.ids))
