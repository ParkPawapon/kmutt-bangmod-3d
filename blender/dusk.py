"""Light the saved daylight model for an illustrative view across Emerald Pond."""

import argparse
import hashlib
import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import configure_cycles

LIGHT_LAYER = "Evening windows"


def light_windows(obj):
    mesh = obj.data
    glass = {
        slot
        for slot, m in enumerate(mesh.materials)
        if m and m.name.startswith("Glazing #")
    }
    if not glass:
        return
    layer = mesh.color_attributes.new(
        name=LIGHT_LAYER, type="FLOAT_COLOR", domain="CORNER"
    )
    for face in mesh.polygons:
        if face.material_index not in glass:
            continue
        # Opposite corners are present in both triangles of each window.
        pts = [mesh.vertices[i].co for i in face.vertices]
        x, y, z = [(min(a) + max(a)) * 0.5 for a in zip(*pts, strict=True)]
        storey = obj["heightM"] / (
            obj.get("floorCount") or max(1, round(obj["heightM"] / 3.75))
        )
        key = (
            f"{obj['featureId']}/{int(x // 5)}/{int(y // 5)}/{round(z / storey - 0.5)}"
        )
        power, tint = hashlib.sha256(key.encode()).digest()[:2]
        factor = 0 if power < 140 else 0.45 + (power - 140) / 150
        if z < 3:
            factor = max(0.38, factor)
        colour = (
            (1, 0.60, 0.27)
            if tint < 127
            else (0.88, 0.92, 1)
            if tint < 199
            else (1, 0.84, 0.63)
        )
        for loop in face.loop_indices:
            layer.data[loop].color = (*[c * factor for c in colour], 1)


def light_materials():
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        tree = material.node_tree
        shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if shader is None:
            continue
        if material.name.startswith("Glazing #"):
            patch = tree.nodes.new("ShaderNodeVertexColor")
            patch.layer_name = LIGHT_LAYER
            patch.location = (-550, -650)
            mask = tree.nodes.new("ShaderNodeMixRGB")
            mask.blend_type = "MULTIPLY"
            mask.inputs[0].default_value = 1
            mask.location = (-300, -650)
            tex = next(
                n
                for n in tree.nodes
                if n.type == "TEX_IMAGE"
                and n.image
                and n.image.colorspace_settings.name == "sRGB"
            )
            tree.links.new(patch.outputs["Color"], mask.inputs[1])
            tree.links.new(tex.outputs["Color"], mask.inputs[2])
            tree.links.new(mask.outputs["Color"], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 3.1
        elif material.name == "Lamp glass":
            shader.inputs["Emission Color"].default_value = (1, 0.65, 0.31, 1)
            shader.inputs["Emission Strength"].default_value = 22


def footlights(scene):
    furniture = bpy.data.objects["Site furniture"]
    mesh = furniture.data
    seen = set()
    group = bpy.data.collections.new("Path lighting")
    scene.collection.children.link(group)
    for poly in mesh.polygons:
        if mesh.materials[poly.material_index].name != "Lamp glass":
            continue
        p = furniture.matrix_world @ poly.center
        if p.z > 6:
            continue
        key = (round(p.x), round(p.y))
        if any(abs(p.x - x) < 1 and abs(p.y - y) < 1 for x, y in seen):
            continue
        seen.add(key)
        light = bpy.data.lights.new("Path light", "POINT")
        light.energy = 135
        light.color = (1, 0.60, 0.31)
        light.shadow_soft_size = 0.17
        obj = bpy.data.objects.new("Path light", light)
        obj.location = p - Vector((0, 0, 0.25))
        group.objects.link(obj)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("OPTIX", "CUDA", "CPU"), default="CPU")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.output.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    if not scene.get("sourceGlbSha256") or scene.get("lightingStudy"):
        raise ValueError("Open the original daylight scene before running this script")
    scene["lightingStudy"] = (
        "Illustrative dusk. No room occupancy or campus lighting survey."
    )
    configure_cycles(scene, args.device, args.preview)
    scene.render.resolution_y = 810 if args.preview else 2160
    scene.cycles.samples = 12 if args.preview else 40
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.max_bounces = 6
    scene.cycles.sample_clamp_indirect = 3
    scene.view_settings.exposure = -0.4
    for obj in scene.objects:
        if obj.type == "MESH" and obj.get("featureId"):
            light_windows(obj)
    light_materials()
    footlights(scene)
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "TEX_SKY")
    sky.sun_elevation = radians(-1.4)
    sky.sun_rotation = radians(55)
    for prop in ("daylightICT", "daylightBasis"):
        if prop in scene:
            del scene[prop]
    sky.sun_size = radians(1.1)
    sky.dust_density = 1.65
    sky.air_density = 1.1
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.72
    # Vary the colour of the sky with elevation, including in pond reflections.
    tree = scene.world.node_tree
    coords = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    tint = ramp.color_ramp
    tint.elements[0].color = (0.72, 0.32, 0.27, 1)
    tint.elements[1].color = (0.036, 0.10, 0.39, 1)
    tint.elements.new(0.13).color = (0.33, 0.38, 0.72, 1)
    tint.elements.new(0.4).color = (0.075, 0.18, 0.54, 1)
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.inputs[0].default_value = 0.68
    coords.location = (-1060, -300)
    split.location = (-840, -300)
    ramp.location = (-620, -300)
    mix.location = (-295, 0)
    tree.links.new(coords.outputs["Generated"], split.inputs[0])
    tree.links.new(split.outputs["Z"], ramp.inputs[0])
    tree.links.new(sky.outputs["Color"], mix.inputs[1])
    tree.links.new(ramp.outputs["Color"], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes["Background"].inputs["Color"])
    data = bpy.data.cameras.new("Emerald Pond at dusk")
    data.lens = 22.5
    data.shift_y = 0.107
    data.clip_end = 3000
    camera = bpy.data.objects.new(data.name, data)
    bpy.data.collections["Cameras"].objects.link(camera)
    camera.location = (107, -33, 5.4)
    camera.rotation_euler = (
        (Vector((49, 45, 7.6)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    scene.camera = camera
    scene.render.filepath = str((args.output / "bangmod-dusk.png").resolve())
    bpy.ops.render.render(write_still=True)
    if not args.preview:
        scene.render.filepath = "//bangmod-dusk.png"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 96
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str((args.output / "kmutt-bangmod-dusk.blend").resolve()),
            compress=True,
        )


if __name__ == "__main__":
    main()
