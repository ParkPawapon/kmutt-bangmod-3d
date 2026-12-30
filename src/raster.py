"""Bounded decoding for the three static image formats in the campus assets."""

import struct

import numpy as np
import skia

MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 32_000_000
MAX_SIDE = 8192
_FORMATS = {
    "JPEG": skia.EncodedImageFormat.kJPEG,
    "WEBP": skia.EncodedImageFormat.kWEBP,
    "PNG": skia.EncodedImageFormat.kPNG,
}


def read_image(path):
    with path.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"Image exceeds byte limit: {path}")
    return data


def decode(data, kind, expected=None):
    """Reject a mismatched container, size or incomplete decode before use."""
    if kind not in _FORMATS or not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Unsupported format or image size")
    if kind == "PNG":
        valid = data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(
            b"\x00\x00\x00\x00IEND\xaeB\x60\x82"
        )
    elif kind == "WEBP":
        valid = (
            data.startswith(b"RIFF")
            and data[8:12] == b"WEBP"
            and struct.unpack_from("<I", data, 4)[0] == len(data) - 8
        )
    else:
        valid = data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9")
    if not valid:
        raise ValueError(f"Invalid or truncated {kind} container")
    codec = skia.Codec.MakeFromData(data)
    if codec is None or codec.getEncodedFormat() != _FORMATS[kind]:
        raise ValueError(f"Cannot read {kind} header")
    w, h = codec.dimensions()
    if min(w, h) < 1 or max(w, h) > MAX_SIDE or w * h > MAX_PIXELS:
        raise ValueError(f"Image exceeds pixel limits: {w} x {h}")
    if expected is not None and (w, h) != expected:
        raise ValueError(f"Expected {expected}, got {(w, h)}")
    if codec.getFrameCount() != 1:
        raise ValueError("Expected one still frame")
    info = skia.ImageInfo.Make(
        w, h, skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType
    )
    pixels = np.empty((h, w, 4), dtype=np.uint8)
    if codec.getPixels(info, pixels, info.minRowBytes()) != skia.Codec.kSuccess:
        raise ValueError(f"Incomplete or damaged {kind} image")
    return pixels


def png(pixels):
    """Encode an opaque greyscale or RGB material tile without colour conversion."""
    if pixels.dtype != np.uint8:
        raise ValueError("Expected unsigned 8-bit texels")
    if pixels.ndim == 2:
        source = pixels.reshape(*pixels.shape, 1).copy(order="C")
        color = skia.kGray_8_ColorType
    elif pixels.ndim == 3 and pixels.shape[2] == 3:
        source = np.full((*pixels.shape[:2], 4), 255, dtype=np.uint8)
        source[:, :, :3] = pixels
        color = skia.kRGBA_8888_ColorType
    else:
        raise ValueError("Expected a greyscale or RGB tile")
    image = skia.Image.fromarray(
        np.ascontiguousarray(source), colorType=color, alphaType=skia.kOpaque_AlphaType
    )
    return bytes(image.encodeToData(skia.kPNG, 100))
