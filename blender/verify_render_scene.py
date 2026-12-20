"""Check the saved Blender delivery, using Blender's Python interpreter."""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    raw = args.model.read_bytes()
    if bpy.context.scene.get("sourceGlbSha256") != hashlib.sha256(raw).hexdigest():
        raise ValueError("Saved Blender scene was not generated from the current GLB")
    size = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20 : 20 + size])
    expected = {
        node["extras"]["featureId"]: node["extras"]
        for node in gltf["nodes"]
        if "featureId" in node.get("extras", {})
    }
    modeled = {
        obj["featureId"]: obj for obj in bpy.context.scene.objects if "featureId" in obj
    }
    if len(expected) != 39 or modeled.keys() != expected.keys():
        raise ValueError("Saved Blender scene does not contain the 39 model records")
    for id_, props in expected.items():
        if modeled[id_]["heightM"] != props["heightM"]:
            raise ValueError(f"Saved Blender height metadata is stale: {id_}")
        if any(
            obj.hide_render for obj in (modeled[id_], *modeled[id_].children_recursive)
        ):
            raise ValueError(
                f"An isolated review view hid a building in the saved campus scene: {id_}"
            )
        if (
            modeled[id_].name
            not in bpy.data.collections[f"{id_[0]} | Buildings"].objects
        ):
            raise ValueError(f"Building is in the wrong collection: {id_}")
    if bpy.utils.blend_paths(packed=False) or bpy.data.texts:
        raise ValueError("Expected a self-contained scene without scripts")
    for block in bpy.data.user_map():
        animation = getattr(block, "animation_data", None)
        if animation and animation.drivers:
            raise ValueError(f"Unexpected animation drivers in {block.name}")
    dusk = bool(bpy.context.scene.get("lightingStudy"))
    if len(bpy.data.cameras) != 19 + int(dusk):
        raise ValueError("Unexpected number of campus and building cameras")
    if dusk and (
        bpy.context.scene.camera.name != "Emerald Pond at dusk" or not bpy.data.lights
    ):
        raise ValueError("Missing lighting or camera for the evening scene")
    if bpy.data.libraries:
        raise ValueError("Delivery scene depends on an external Blender library")
    textures = [image for image in bpy.data.images if image.source == "FILE"]
    if len(textures) != len(gltf["images"]) or any(
        i.packed_file is None for i in textures
    ):
        raise ValueError("Every GLB texture must be packed in the Blender scene")

    def digest(blob):
        return hashlib.sha256(blob).digest()

    packed = sorted(digest(bytes(tex.packed_file.data)) for tex in textures)
    expected_textures = []
    for image in gltf["images"]:
        view = gltf["bufferViews"][image["bufferView"]]
        offset = 28 + size + view.get("byteOffset", 0)
        expected_textures.append(digest(raw[offset : offset + view["byteLength"]]))
    if packed != sorted(expected_textures):
        raise ValueError("Saved Blender textures differ from the source GLB")
    if not any(tuple(i.size) == (2048, 2048) for i in textures):
        raise ValueError("Missing full-resolution sign lettering")
    plants = [obj for obj in bpy.context.scene.objects if obj.name.startswith("Tree ")]
    if (
        len(plants) != sum(n["name"].startswith("Tree ") for n in gltf["nodes"])
        or len({p.data for p in plants}) != 8
    ):
        raise ValueError("Tree instances lost their shared meshes")
    if (
        bpy.context.scene.render.engine != "CYCLES"
        or bpy.context.scene.cycles.samples != 96
    ):
        raise ValueError("Final scene must retain Cycles 96-sample render settings")
    print(
        f"PASS GLB SHA-256, 39 buildings, {len(bpy.data.cameras)} cameras, {len(textures)} packed textures, {len(plants)} trees, no external libraries, Cycles 96 samples"
    )


if __name__ == "__main__":
    main()
