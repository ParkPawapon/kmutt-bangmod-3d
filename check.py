"""Run the independent model, provenance and export checks offline."""

import argparse
import csv
import hashlib
import json
import re
import struct
import subprocess
import sys
import warnings
from pathlib import Path
from urllib.parse import unquote, urlsplit

from compression import zstd
from PIL import Image

ROOT = Path(__file__).resolve().parent
REFERENCES = ROOT / "references"


def check_source_url(value):
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or "\\" in value
    ):
        raise ValueError(f"Expected a public HTTPS link: {value}")


def photo_file(folder, name):
    if not re.fullmatch(r"[^/\\:\x00-\x1f]+\.jpe?g", name, re.IGNORECASE):
        raise ValueError(f"Invalid JPEG filename: {name}")
    path = folder / name
    if (
        path.is_symlink()
        or not path.is_file()
        or path.resolve().parent != folder.resolve()
    ):
        raise ValueError(f"Expected a regular photo file: {name}")
    return path


def check_photos():
    with (REFERENCES / "LICENSES.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    files = set()
    credits = (REFERENCES / "README.md").read_text(encoding="utf-8")
    for row in rows:
        for key in ("author", "source_page", "license", "license_url"):
            if not row[key] or row[key] not in credits:
                raise ValueError(f"Missing {key} for {row['source_page']}")
        check_source_url(row["source_page"])
        check_source_url(row["license_url"])
        name = row["file"]
        if not name and row["variant"] == "Source link only":
            continue
        if not name or name != Path(name).name or name in files:
            raise ValueError(f"Invalid or duplicate photo: {name}")
        files.add(name)
        path = photo_file(REFERENCES / "photos", name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Photo checksum changed: {name}")
        with Image.open(path, formats=("JPEG",)) as image:
            if image.size != (int(row["width"]), int(row["height"])):
                raise ValueError(f"Photo size differs from the credits: {name}")
            image.verify()
    if not files or files != {
        p.name for p in (REFERENCES / "photos").iterdir() if p.is_file()
    }:
        raise ValueError("Photo files and credit register disagree")
    print(f"Credited photos: {len(files)}. Additional links: {len(rows) - len(files)}")


def check_sources():
    registry = json.loads((REFERENCES / "tour.json").read_bytes())
    check_source_url(registry["source"])
    cameras = {c["cameraIndex"]: c["source"] for c in registry["cameras"]}
    buildings = {b["featureId"]: b for b in registry["buildings"]}
    catalog = json.loads((ROOT / "data/buildings.json").read_bytes())
    if len(buildings) != len(registry["buildings"]) or set(buildings) != {
        r["featureId"] for r in catalog
    }:
        raise ValueError("Tour index and building catalog disagree")
    if len(cameras) != len(registry["cameras"]) or any(
        url != f"{registry['source']}#media-index={i}" for i, url in cameras.items()
    ):
        raise ValueError("Check Virtual Tour camera identifiers")
    for model in sorted((ROOT / "models").glob("*.glb")):
        data = model.read_bytes()
        magic, version, length, size, marker = struct.unpack_from("<4sIII4s", data)
        if (magic, version, length, marker) != (b"glTF", 2, len(data), b"JSON"):
            raise ValueError(f"Invalid GLB header: {model.name}")
        doc = json.loads(data[20 : 20 + size])
        if any(
            "uri" in item for key in ("buffers", "images") for item in doc.get(key, [])
        ):
            raise ValueError(f"External resource in {model.name}")
        group = next(n for n in doc["nodes"] if n["name"] == "Buildings")
        nodes = [doc["nodes"][i]["extras"] for i in group["children"]]
        if len(nodes) != 39 or {n["featureId"] for n in nodes} != set(buildings):
            raise ValueError(f"Building IDs disagree in {model.name}")
        if model.name == "kmutt-bangmod.glb":
            continue
        for node in nodes:
            row = buildings[node["featureId"]]
            check_source_url(row["atlasSource"])
            indices = set(row["contextCameras"])
            used = {int(i) for i in re.findall(r"media-index=(\d+)", json.dumps(node))}
            if (
                not indices
                or not used <= indices <= cameras.keys()
                or row["atlasSource"] != node["facadeSource"]
            ):
                raise ValueError(f"Check sources for {node['featureId']}")
    print(f"{len(buildings)} buildings and {len(cameras)} exterior camera links")


def check_link(root, page, value):
    url = urlsplit(value)
    if url.scheme or url.netloc:
        check_source_url(value)
        return
    local = unquote(url.path)
    if not local:
        return
    # Reject absolute or network paths before any filesystem access.
    if local.startswith("/") or "\\" in local or ":" in local:
        raise ValueError(f"Unexpected path in {page.name}: {value}")
    target = (page.parent / local).resolve()
    if not target.is_relative_to(root) or not target.exists():
        raise ValueError(f"{page.name}: missing or out-of-tree link {value}")


def check_links():
    for directory in (ROOT, REFERENCES, ROOT / "data", ROOT / "previews"):
        for page in directory.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
                check_link(ROOT, page, link)
    print("Documentation links OK (offline)")


def read_scene(path, limit=192 * 1024 * 1024):
    # The two scenes expand to about 126 and 164 MiB each. Bound the decoder window
    # and the total size, including concatenated frames.
    options = {zstd.DecompressionParameter.window_log_max: 26}
    with zstd.open(path, "rb", options=options) as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Blender scene exceeds the expanded size limit")
    return data


def check_release():
    # The exporter embeds its input hash in the compressed Blender scene.
    folder = ROOT / "models"
    expected = hashlib.sha256(
        (folder / "kmutt-bangmod-detail.glb").read_bytes()
    ).hexdigest()
    for name in ("kmutt-bangmod.blend", "kmutt-bangmod-dusk.blend"):
        check_scene(folder / name, expected)
    check_gallery()


def check_scene(path, expected):
    scene = read_scene(path)
    if not scene.startswith(b"BLENDER") or expected.encode("ascii") not in scene:
        raise ValueError(
            "Regenerate the compressed Blender scene from the current detail GLB"
        )
    if any(path in scene for path in (b":\\Users\\", b"/Users/", b"/home/")):
        raise ValueError("Remove local home-directory paths before publishing")


def check_gallery():
    gallery = ROOT / "previews"
    for folder, count, size in [
        (gallery, 19, (3840, 2560)),
        (gallery / "studies", 12, (2560, 1600)),
        (gallery / "lighting", 1, (3840, 2160)),
        (gallery / "elevations", 5, (5760, 5250)),
    ]:
        files = list(folder.glob("*.webp"))
        if len(files) != count:
            raise ValueError(f"Unexpected number of previews in {folder}")
        for path in files:
            with Image.open(path, formats=("WEBP",)) as image:
                if image.size != size:
                    raise ValueError(f"Unexpected dimensions: {path}")
                image.load()
    print("Blender input SHA-256 and all preview images OK")


if __name__ == "__main__":
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--release",
        action="store_true",
        help="Also check the published Blender scene and renders",
    )
    args = parser.parse_args()
    for script in (
        "build",
        "build_detail",
        "verify_web_model",
        "verify_joinery",
        "verify_reveal_normals",
        "verify_landmarks",
        "verify_aerial_details",
        "verify_profiles",
        "fieldwork",
        "view_guide",
    ):
        flags = (
            ["--check"]
            if script.startswith("build") or script in ("fieldwork", "view_guide")
            else []
        )
        subprocess.run(
            [sys.executable, str(ROOT / "src" / f"{script}.py"), *flags], check=True
        )
    check_sources()
    check_photos()
    check_links()
    if args.release:
        check_release()
