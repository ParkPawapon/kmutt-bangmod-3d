"""Building signs transcribed from exterior photos and placed on the model."""

import hashlib
import json
from dataclasses import dataclass
from math import atan2, cos, pi, sin
from pathlib import Path

import skia
import uharfbuzz as hb
from shapely.geometry import Point

from entries import select_entry_wall
from facades import fibo_front_edge, paint, solid
from geometry import Surface
from raster import decode, read_image
from roof_studies import S14_SIGN_CENTER, S14_SIGN_HEIGHT, S14_SIGN_WIDTH, s14_lettering
from wall import Wall

ATLAS = "https://bgm.kmutt.ac.th/MapNavi/"


@dataclass(frozen=True)
class Sign:
    lines: tuple[str, ...]
    target: str | tuple[float, float] | None
    width: float
    height: float
    center: float
    along: float = 0.5
    offset: float = 0.055
    ink: str = "232c2c"
    backing: str | None = None
    pole: bool = False
    source: str | None = None
    roof: bool = False
    arc: float | None = None


ORANGE = "ad420e"
YELLOW = "ebb837"
WHITE = "f4f0df"

# Center is the modeled sign center above grade. Position and dimensions are photo estimates.
# Targets select the outward facade. An omitted target uses the existing frontage reference.
SIGNS = {
    "N1": (Sign(("N1",), "N2", 1.55, 0.65, 4.5, 0.72),),
    "N2": (
        Sign(
            ("สำนักงานอธิการบดี", "OFFICE OF THE PRESIDENT"),
            None,
            6.4,
            0.97,
            7.3,
            0.71,
            0.32,
            backing=WHITE,
        ),
    ),
    "N3": (Sign(("N3",), "N2", 1.75, 0.72, 10.35, 0.82, 0.48, backing=WHITE),),
    "N4": (Sign(("N4",), "N2", 1.8, 0.72, 13.75, 0.82, 0.62, backing=WHITE),),
    "N5": (
        Sign(("N5",), "N6", 1.35, 0.52, 3.35, 0.58, 1.34, backing=YELLOW),
        Sign(
            (
                "ศูนย์เครื่องมือวิทยาศาสตร์เพื่อมาตรฐานและอุตสาหกรรม",
                "Scientific Instrument Center for Standard and Industry",
            ),
            "N6",
            6.5,
            1.32,
            0.67,
            0.28,
            0.56,
            "d9b66a",
            "383735",
        ),
    ),
    "N6": (
        Sign(
            ("ภาควิชาจุลชีววิทยา",),
            "N7",
            3.9,
            0.60,
            3.12,
            offset=0.31,
            ink=WHITE,
            backing="423329",
        ),
    ),
    "N7": (
        Sign(
            ("อาคารปฏิบัติการทางวิทยาศาสตร์", "SCIENCE LABORATORIES BUILDING"),
            None,
            7.5,
            1.16,
            6.48,
            offset=0.32,
            backing=WHITE,
        ),
        Sign(
            ("สำนักงานคณบดี คณะวิทยาศาสตร์", "OFFICE OF THE DEAN FACULTY OF SCIENCE"),
            None,
            5.5,
            0.84,
            3.30,
            offset=1.49,
            backing="d6bf6c",
        ),
    ),
    "N8": (Sign(("N8",), None, 1.30, 0.62, 2.68, 0.82, backing=YELLOW),),
    "N9": (Sign(("FIBO",), None, 4.6, 1.30, 28.20, 0.70, 1.42, ink="ac4827"),),
    "N10": (
        Sign(("N10",), None, 1.92, 0.76, 10.24, 0.405, 0.115),
        Sign(("สำนักหอสมุด",), None, 5.8, 0.93, 5.13, offset=0.08),
        Sign(("LIBRARY",), None, 2.8, 0.48, 4.31, offset=0.08),
    ),
    "N13": (Sign(("N13",), None, 2.2, 0.83, 8.20, 0.165),),
    "S1": (
        Sign(
            ("S1",),
            "learning-garden",
            1.75,
            0.83,
            7.53,
            0.90,
            0.40,
            backing=WHITE,
            ink="a64b50",
        ),
    ),
    "S12": (Sign(("S12",), "S15", 2.36, 1.05, 35.62, 0.12, 0.68, backing=WHITE),),
    "N11": (
        Sign(
            ("คณะเทคโนโลยีสารสนเทศ", "School of Information Technology"),
            None,
            6.2,
            0.97,
            5.05,
            0.76,
            ink="656b62",
            source="https://www.kmutt.ac.th/virtual/bangmod/#media-index=16",
        ),
        Sign(("N11",), None, 1.8, 0.73, 17.55, 0.24, 0.38, backing=WHITE),
    ),
    "N12": (Sign(("N12",), "N15", 2.1, 0.96, 20.5, 0.26),),
    "N14": (Sign(("N14",), "N15", 1.6, 0.75, 3.9, 0.23, 0.25, backing=WHITE),),
    "N15": (
        Sign(("N15",), None, 2.0, 0.90, 31.25, 0.87),
        Sign(
            ("คณะศิลปศาสตร์", "SCHOOL OF LIBERAL ARTS"),
            None,
            7.2,
            1.02,
            3.36,
            offset=1.80,
            ink="303738",
            backing="dddcd4",
        ),
    ),
    "N16": (
        Sign(
            ("LX", "LEARNING EXCHANGE"),
            "emerald-pond",
            7.2,
            0.72,
            10.55,
            0.45,
            1.02,
            ink="9a3d23",
            source="https://commons.wikimedia.org/wiki/File:KMUTT_Bangmod_6.jpg",
        ),
    ),
    "N17": (Sign(("N17",), "N19", 1.52, 0.65, 3.67, 0.30, 1.4, backing=YELLOW),),
    "N18": (Sign(("N18",), "learning-garden", 1.5, 0.65, 2.92, 0.43, backing=YELLOW),),
    "N19": (
        Sign(("GMI+",), None, 2.8, 1.20, 5.75, 0.27, ink="274677"),
        Sign(
            (
                "Graduate School of Management and Innovation",
                "บัณฑิตวิทยาลัยการจัดการและนวัตกรรม",
            ),
            None,
            8.8,
            1.15,
            5.68,
            0.54,
            0.59,
            backing=WHITE,
        ),
    ),
    "N20": (Sign(("N20",), None, 1.65, 0.63, 5.75, 0.26, backing=YELLOW),),
    "S2-seminar": (
        Sign(("S2",), "S1", 1.34, 0.55, 2.7, 0.23, backing=ORANGE, ink=WHITE),
    ),
    "S3": (
        Sign(
            ("innovative learning institute",),
            None,
            7.6,
            0.74,
            5.08,
            offset=0.47,
            ink="2b5750",
            backing="d8e0db",
        ),
        Sign(("S3",), None, 1.35, 0.60, 3.05, 0.22, 0.47, ink=WHITE, backing=ORANGE),
    ),
    "S5": (Sign(("S", "5"), "S6", 0.65, 1.05, 2.42, 0.76, 1.10, WHITE, ORANGE, True),),
    "S6": (
        Sign(
            ("S6",),
            "S9",
            2.4,
            1,
            34.78,
            0.18,
            0.80,
            backing=WHITE,
            ink="a64b50",
            source="https://www.kmutt.ac.th/virtual/bangmod/#media-index=24",
        ),
        Sign(("S", "6"), "S5", 0.65, 1.05, 2.42, 0.24, 1.10, WHITE, ORANGE, True),
    ),
    "S7": (Sign(("S7",), "S5", 0.9, 0.48, 3.40, 0.24, 0.61, WHITE, ORANGE),),
    "S8": (
        Sign(("S8",), (85, -274), 1.62, 0.78, 18.56, 0.12, 0.14),
        Sign(("S8",), (85, -274), 1.08, 0.49, 2.45, 0.30, 1.20, WHITE, ORANGE, True),
    ),
    "S9": (
        Sign(("S9",), None, 1.56, 0.70, 20.97, arc=-0.15),
        Sign(
            (
                "คณะพลังงานสิ่งแวดล้อมและวัสดุ",
                "SCHOOL OF ENERGY",
                "ENVIRONMENT AND MATERIALS",
            ),
            None,
            4.86,
            1.78,
            14.28,
            arc=-0.43,
            source="https://seem.kmutt.ac.th/wp-content/uploads/2026/02/s9-1.png",
        ),
        Sign(("S9",), None, 1.5, 0.62, 3.72, 0.56, 0.96, ink=WHITE, backing=ORANGE),
    ),
    "S10": (Sign(("S10",), "learning-garden", 2.65, 0.98, 3.15, 0.75, 0.24, "a43f2d"),),
    "S4-11-floors": (
        Sign(
            ("อาคารวิศววัฒนะ",),
            "learning-garden",
            5.1,
            0.72,
            7.3,
            0.31,
            ink="e0be72",
            backing="4d4443",
        ),
        Sign(
            ("ภาควิชาวิศวกรรมคอมพิวเตอร์", "Department of Computer Engineering"),
            "learning-garden",
            8.2,
            1.15,
            4.65,
            0.61,
            ink=WHITE,
        ),
    ),
    "S4-4-floors": (Sign(("S4",), "learning-garden", 1.65, 0.72, 13.45, 0.20),),
    "S11": (Sign(("S11",), "S15", 2.1, 0.92, 33.80, 0.75),),
    "S13": (Sign(("S13",), "sports-field", 2.3, 1.02, 26.25, 0.75),),
    "S14": (
        Sign(("S14",), None, 1.15, 0.60, 3.65, 0.26, 0.53, backing=ORANGE, ink=WHITE),
        Sign(
            ("KMUTT",),
            S14_SIGN_CENTER,
            S14_SIGN_WIDTH,
            S14_SIGN_HEIGHT,
            13.0,
            ink="b86148",
            source="https://www.kmutt.ac.th/virtual/bangmod/#media-index=105",
            roof=True,
        ),
    ),
    "S15": (
        Sign(("S15",), None, 2.0, 0.79, 11.78, 0.24, 0.47),
        Sign(
            ("ภาควิชาวิศวกรรมเคมี", "DEPARTMENT OF CHEMICAL ENGINEERING"),
            None,
            12.0,
            1.27,
            10.62,
            0.82,
            0.47,
        ),
    ),
}


FONTS = Path(__file__).resolve().parent / "fonts"
LETTERING = Path(__file__).resolve().parent / "sign-atlas.png"


def sign_layout():
    """Keep the pixel positions and GLB texture coordinates in one place."""
    signs = [sign for records in SIGNS.values() for sign in records]
    slots, slot_width, slot_height = 4, 512, 144
    width = slots * slot_width
    height = 1 << (((len(signs) + slots - 1) // slots * slot_height) - 1).bit_length()
    cells = []
    for i, sign in enumerate(signs):
        span_x = min(
            slot_width - 16, round((slot_height - 16) * (sign.width / sign.height))
        )
        span_y = round(span_x / (sign.width / sign.height))
        x, y = (i % slots) * slot_width + 8, (i // slots) * slot_height + 8
        cells.append((sign, x, y, span_x, span_y))
    return (width, height), cells


def atlas_fingerprint(size, cells, png):
    # Changes in wall position do not require re-typesetting the sign.
    inputs = [size, [(s.lines, s.ink, *rect) for s, *rect in cells]]
    digest = hashlib.sha256(json.dumps(inputs, ensure_ascii=False).encode("utf-8"))
    for name in ("Outfit.ttf", "NotoSansThai.ttf"):
        digest.update((FONTS / name).read_bytes())
    return {
        "layoutAndFonts": digest.hexdigest(),
        "png": hashlib.sha256(png).hexdigest(),
    }


def sign_atlas(glb):
    size, cells = sign_layout()
    png = read_image(LETTERING)
    decode(png, "PNG", size)
    hashes = json.loads(LETTERING.with_suffix(".json").read_bytes())
    if hashes != atlas_fingerprint(size, cells, png):
        raise ValueError(
            "Stale sign atlas. Run python src/signs.py before building the GLB."
        )
    width, height = size
    uv = {
        sign: (x / width, y / height, (x + w) / width, (y + h) / height)
        for sign, x, y, w, h in cells
    }
    return glb.lettering(png), uv


def sign_font(name):
    """Use the bundled variable font at weight 600."""
    face = skia.Typeface.MakeFromFile(str(FONTS / name))
    if face is None:
        raise ValueError(f"Cannot load {name}")
    variation = skia.FontArguments.VariationPosition
    weight = variation.Coordinate(int.from_bytes(b"wght", "big"), 600)
    coordinates = variation.Coordinates([weight])
    position = variation(coordinates)
    semibold = face.makeClone(skia.FontArguments().setVariationDesignPosition(position))
    if semibold is None or semibold.fontStyle().weight() != 600:
        raise ValueError(f"Missing semibold axis in {name}")
    shaping = hb.Font(hb.Face((FONTS / name).read_bytes()))
    shaping.set_variations({"wght": 600})
    shaping.scale = (84 * 64, 84 * 64)
    return skia.Font(semibold, 84), shaping


def shape_line(line, fonts):
    """Position glyphs from the same bundled face on every platform."""
    font, shaping = fonts
    text = hb.Buffer()
    text.add_str(line)
    text.guess_segment_properties()
    hb.shape(shaping, text)
    ids = [g.codepoint for g in text.glyph_infos]
    if not ids or 0 in ids:
        raise ValueError(f"Missing sign glyph: {line}")
    positions = []
    x = y = 0
    for pos in text.glyph_positions:
        positions.append(skia.Point((x + pos.x_offset) / 64, -(y + pos.y_offset) / 64))
        x += pos.x_advance
        y += pos.y_advance
    builder = skia.TextBlobBuilder()
    builder.allocRunPos(font, ids, positions)
    blob = builder.make()
    if not blob or blob.bounds().isEmpty():
        raise ValueError(f"Empty sign text: {line}")
    return blob


def lettering_png(size, cells):
    """Shape each line before centring it, including Thai combining marks."""
    surface = skia.Surface(*size)
    canvas = surface.getCanvas()
    canvas.clear(skia.ColorTRANSPARENT)
    outfit = sign_font("Outfit.ttf")
    thai = sign_font("NotoSansThai.ttf")
    for sign, x, y, span_x, span_y in cells:
        line_height = (span_y - 12) / len(sign.lines)
        paint = skia.Paint(Color=int(sign.ink, 16) | 0xFF000000, AntiAlias=True)
        for index, line in enumerate(sign.lines):
            font = thai if any("\u0e00" <= ch <= "\u0e7f" for ch in line) else outfit
            blob = shape_line(line, font)
            rect = blob.bounds()
            scale = min(
                (span_x - 14) / rect.width(), line_height * 0.92 / rect.height()
            )
            canvas.save()
            canvas.translate(x + span_x / 2, y + 6 + (index + 0.5) * line_height)
            canvas.scale(scale, scale)
            canvas.drawTextBlob(blob, -rect.centerX(), -rect.centerY(), paint)
            canvas.restore()
    return bytes(surface.makeImageSnapshot().encodeToData(skia.kPNG, 100))


def render_lettering():
    """Rebuild the shared PNG only when editing lettering or fonts."""
    size, cells = sign_layout()
    png = lettering_png(size, cells)
    LETTERING.write_bytes(png)
    LETTERING.with_suffix(".json").write_text(
        json.dumps(atlas_fingerprint(size, cells, png), indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Prepared {len(cells)} signs in {LETTERING.name}")


def sign_post(edge, center, offset):
    return edge.band(center - 0.044, center + 0.044, offset - 0.077, offset - 0.003)


def curved_letters(sign, outline, target, region):
    """Wrap S9 lettering over the circular chords, clear of the recessed strip."""
    cx, cy = outline.centroid.coords[0]
    radius = (outline.bounds[2] - cx) + 0.023
    direction = atan2(target.y - cy, target.x - cx) + sign.arc
    u1, v1, u2, v2 = region
    output, uvs = Surface(), []
    for i in range(12):
        points = []
        for t in (i / 12, (i + 1) / 12):
            angle = direction + (t - 0.5) * sign.width / radius
            points.append((cx + radius * cos(angle), cy + radius * sin(angle)))
        wall = Wall(*points)
        letters = Surface()
        wall.panel(
            letters,
            0,
            wall.length,
            sign.center - sign.height / 2,
            sign.center + sign.height / 2,
        )
        a, b = (u1 + (u2 - u1) * t / 12 for t in (i, i + 1))
        base = len(output.positions)
        output.positions.extend(letters.positions)
        output.normals.extend(letters.normals)
        output.indices.extend(base + j for j in letters.indices)
        uvs.extend(((a, v2), (b, v2), (b, v1), (a, v1)))
    return output, uvs


def building_signs(
    glb,
    id_,
    code,
    footprint,
    frontage,
    entry_target,
    footprints,
    exterior,
    ground,
    atlas,
    *,
    round_wall=None,
):
    material, regions = atlas
    boards, labels, evidence = {}, [], []
    for sign in SIGNS.get(id_, ()):
        if sign.arc is not None:
            if id_ != "S9" or round_wall is None:
                raise ValueError("Circular signage requires the S9 research wing")
            patch, uvs = curved_letters(sign, round_wall, frontage, regions[sign])
            labels.append(glb.primitive(patch, material, uvs=uvs))
            evidence.append(
                {
                    "lines": sign.lines,
                    "source": sign.source or f"{ATLAS}{code}.html",
                    "placement": "round wing",
                }
            )
            continue
        if sign.roof:
            if id_ != "S14":
                raise ValueError("No reviewed roof projection for this sign")
            letters = s14_lettering(sign)
            u1, v1, u2, v2 = regions[sign]
            east, north = sign.target
            uvs = [
                (
                    u1 + (u2 - u1) * ((-z - north) / sign.width + 0.5),
                    v1 + (v2 - v1) * ((x - east) / sign.height + 0.5),
                )
                for x, _, z in letters.positions
            ]
            labels.append(glb.primitive(letters, material, uvs=uvs))
            evidence.append(
                {"lines": sign.lines, "source": sign.source, "placement": "curved roof"}
            )
            continue
        target = frontage or entry_target
        if isinstance(sign.target, str):
            target = footprints[sign.target].representative_point()
        elif sign.target:
            target = Point(sign.target)
        segment = (
            fibo_front_edge(footprint, target)
            if id_ == "N9"
            else select_entry_wall(
                footprint, target, mapped_approach=id_ in {"N7", "S3"}
            )
        )
        edge = Wall(*segment)
        center = edge.length * sign.along
        half = min(sign.width / 2, edge.length * 0.43)
        center = max(half + 0.12, min(center, edge.length - half - 0.12))
        left, right = center - half, center + half
        bottom, top = sign.center - sign.height / 2, sign.center + sign.height / 2
        offset = next(
            (
                value
                for value in (sign.offset, 0.66 * sign.offset, 0.10, 1.5 * sign.offset)
                if exterior.covers(
                    edge.band(left, right, max(0.004, value - 0.067), value + 0.014)
                )
                and (not sign.pole or ground.covers(sign_post(edge, center, value)))
            ),
            None,
        )
        if id_ == "N13":
            # The trellis rail at 66% of the rib sweep is inside the roof edge.
            offset = -0.13 - 2.30 * (1 - cos(0.66 * pi / 2)) + 0.028
            if not footprint.covers(
                edge.band(left, right, offset - 0.04, offset + 0.01)
            ):
                raise ValueError("N13 lettering misses the roof screen")
            for base in (left + 0.13, right - 0.13):
                edge.bar(
                    boards.setdefault(WHITE, Surface()),
                    base - 0.018,
                    base + 0.018,
                    7.96,
                    top,
                    offset - 0.04,
                    offset,
                )
        if offset is None:
            raise ValueError(f"{id_}: Sign position overlaps adjacent geometry")
        if sign.backing:
            board = boards.setdefault(sign.backing, Surface())
            plate = edge.band(left, right, offset - 0.065, offset)
            solid(board, plate, bottom, top)
            if not sign.pole and offset > 0.10:
                for mount in (center - half * 0.70, center + half * 0.70):
                    edge.bar(
                        boards.setdefault("757b78", Surface()),
                        mount - 0.035,
                        mount + 0.035,
                        sign.center - 0.046,
                        sign.center + 0.046,
                        0,
                        offset - 0.065,
                    )
            if sign.pole:
                solid(
                    boards.setdefault("757b78", Surface()),
                    sign_post(edge, center, offset),
                    0.02,
                    top,
                )
        letters = Surface()
        edge.panel(letters, left, right, bottom, top, offset + 0.004)
        u1, v1, u2, v2 = regions[sign]
        labels.append(
            glb.primitive(
                letters, material, uvs=((u1, v2), (u2, v2), (u2, v1), (u1, v1))
            )
        )
        evidence.append(
            {"lines": sign.lines, "source": sign.source or f"{ATLAS}{code}.html"}
        )
    return [
        *(
            glb.primitive(board, paint(glb, f"Sign backing #{color}", color))
            for color, board in boards.items()
        ),
        *labels,
    ], evidence


if __name__ == "__main__":
    render_lettering()
