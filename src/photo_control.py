"""Check a visible corner against independent, calibrated camera observations.

Accept local, metric, positive-depth pinhole cameras and undistorted pixels.
Keep the check image out of the fit. Never write to the model or photo register.
"""

import argparse
import json
from math import isfinite
from pathlib import Path

import numpy as np

from build import DATA, PREFIX


def array(value, shape):
    data = np.asarray(value, dtype=float)
    if data.shape != shape or not np.isfinite(data).all():
        raise ValueError(f"Expected finite values with shape {shape}")
    return data


def camera(obs):
    projection = array(obs["projection"], (3, 4))
    uv = array(obs["pixel"], (2,))
    size = array(obs["imageSize"], (2,))
    if (uv < 0).any() or (uv >= size).any() or (size != np.floor(size)).any():
        raise ValueError("Check image size and pixel coordinates")
    matrix = projection[:, :3]
    if np.linalg.cond(matrix) > 1e8:
        raise ValueError("Singular or poorly conditioned camera")
    centre = np.linalg.solve(matrix, -projection[:, 3])
    ray = np.linalg.solve(matrix, [*uv, 1])
    return projection, uv, centre, ray / np.linalg.norm(ray)


def measure(record, tolerance_px):
    """Fit a point by minimizing the sum of squared distances to viewing rays."""
    if not isfinite(tolerance_px) or tolerance_px <= 0:
        raise ValueError("Use a positive pixel tolerance")
    snapshot = json.loads((DATA / f"{PREFIX}.geojson").read_bytes())
    ids = {
        f["id"] for f in snapshot["features"] if f["properties"]["kind"] == "building"
    }
    if record["featureId"] not in ids:
        raise ValueError("Unknown building")
    views = record["fit"]
    if not isinstance(views, list) or len(views) < 2:
        raise ValueError("Use at least two fit views and one independent check")
    observations = [*views, record["check"]]
    names = [o["image"] for o in observations]
    if any(not isinstance(n, str) or not n.strip() for n in names) or len(
        set(names)
    ) != len(names):
        raise ValueError("Use distinct image identifiers")
    cameras = [camera(o) for o in observations]
    planes, rhs = [], []
    for i, (_, _, centre, ray) in enumerate(cameras):
        if any(np.linalg.norm(centre - prev[2]) < 0.01 for prev in cameras[:i]):
            raise ValueError("Each image needs a different camera centre")
        if i < len(views):
            plane = np.eye(3) - np.outer(ray, ray)
            planes.append(plane)
            rhs.append(plane @ centre)
    system = np.vstack(planes)
    if np.linalg.cond(system) > 50:
        raise ValueError("Insufficient parallax. Use more widely separated views")
    point = np.linalg.lstsq(system, np.concatenate(rhs), rcond=None)[0]
    errors = {}
    for name, (projection, pixel, _, _) in zip(names, cameras, strict=True):
        projected = projection @ [*point, 1]
        if projected[2] <= 0:
            raise ValueError(f"{name} sees the point behind the camera")
        error = float(np.linalg.norm(projected[:2] / projected[2] - pixel))
        if not isfinite(error) or error > tolerance_px:
            raise ValueError(
                f"{name} reprojection error {error:.2f} px exceeds tolerance"
            )
        errors[name] = round(error, 4)
    result = {
        "featureId": record["featureId"],
        "localENUmetres": point.round(4).tolist(),
        "checkImage": names[-1],
        "reprojectionPixels": errors,
    }
    if "modelENUmetres" in record:
        delta = point - array(record["modelENUmetres"], (3,))
        result["observedMinusModelM"] = delta.round(4).tolist()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation", type=Path)
    parser.add_argument("--max-pixels", type=float, required=True)
    args = parser.parse_args()
    try:
        data = json.loads(args.observation.read_bytes())
        print(json.dumps(measure(data, args.max_pixels), indent=2, allow_nan=False))
    except (
        KeyError,
        TypeError,
        ValueError,
        OverflowError,
        OSError,
        np.linalg.LinAlgError,
    ) as error:
        parser.exit(1, f"Cannot validate observation. {error}\n")
