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
    "science-entry": ((133.5, 180.3, 3.55), (146.2, 176.9, 1.7), 31, 1.94),
    "research-deck": ((-16.45, -283.9, 22.18), (-13.5, -290.25, 25.9), 43, 1.45),
    "fibo-housings": ((27.5, 334, 29.5), (17, 335.8, 35), 41, 2.74),
    "s4-windows": ((96.6, -142.4, 5.5), (92.5, -147.8, 3.8), 32, 3.2),
    "library-entry": ((10.35, 102.6, 3.0), (4.1, 93.3, 1.65), 34, 3.18),
    "s3-entry": ((137.2, -144.8, 2.1), (130.9, -144.3, 1.1), 37, 5.77),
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
    if args.device == "OPTIX":
        scene.cycles.denoiser = "OPTIX"
    scene.cycles.samples = 5 if args.preview else 32
    scene.cycles.adaptive_threshold = 0.034
    scene.cycles.max_bounces = 5
    scene.render.resolution_x = 800 if args.preview else 2560
    scene.render.resolution_y = 500 if args.preview else 1600
    scene.view_settings.exposure = -1.18
    sky.sun_elevation = 0.66
    for key in args.view or VIEWS:
        target, position, lens, sky.sun_rotation = VIEWS[key]
        # Keep the entrance readable between the two trees beside the path.
        sky.sun_elevation = 1.23 if key == "library-entry" else 0.66
        scene.view_settings.exposure = -0.55 if key == "library-entry" else -1.18
        camera = closeup(
            scene, key, Vector(target), Vector(position) - Vector(target), lens
        )
        scene.camera = camera
        scene.render.filepath = str((args.output / f"{key}.png").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
