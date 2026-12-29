"""Render the photo study plates from the saved daylight file without changing it."""

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import closeup, configure_cycles

# Target, camera position, focal length, sky rotation. These are presentation
# angles in the local model, not calibrated matches to camera positions on site.
VIEWS = {
    "president": ((121, 44, 19), (154, -25, 55), 33, 2.48),
    "garden": ((79, -111, 12), (60, -49, 17), 29, 0.65),
    "residences": ((85, -264, 18), (27, -355, 50), 32, 3.75),
    "energy": ((-26, -273, 18), (14, -337, 49), 29, 2.65),
    "science": ((50, 163, 15), (72, 253, 60), 29, 1.28),
    "terraces": ((23, 52, 32), (-58, 0, 78), 30, 4.5),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("OPTIX", "CUDA", "CPU"), default="CPU")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--view", choices=VIEWS, action="append")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.output.mkdir(exist_ok=True, parents=True)
    scene = bpy.context.scene
    sky = next(n for n in scene.world.node_tree.nodes if n.type == "TEX_SKY")
    configure_cycles(scene, args.device, True)
    scene.cycles.samples = 5 if args.preview else 32
    scene.cycles.adaptive_threshold = 0.034
    scene.cycles.max_bounces = 5
    scene.render.resolution_x = 800 if args.preview else 2560
    scene.render.resolution_y = 500 if args.preview else 1600
    scene.view_settings.exposure = -1.18
    sky.sun_elevation = 0.66
    for key in args.view or VIEWS:
        target, position, lens, sky.sun_rotation = VIEWS[key]
        camera = closeup(
            scene, key, Vector(target), Vector(position) - Vector(target), lens
        )
        scene.camera = camera
        scene.render.filepath = str((args.output / f"{key}.png").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
