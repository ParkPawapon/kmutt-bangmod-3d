"""Build the detailed, self-contained Bangmod GLB from the checked-in source data."""

import argparse
import json

from shapely import union_all
from shapely.geometry import Point

from aerial_details import AERIAL_DETAILS
from athletics_details import ATHLETICS_SOURCE
from build import DATA, MODELS, PREFIX
from entries import ENTRIES
from facades import OBSERVED, facade_mesh
from geometry import load_footprints, local_projection
from glb import Glb
from lx_exterior import PODIUM_FLOORS, SOLAR_STUDY
from massing import height_break
from oblique_studies import ROOF_VIEWS, party_heights
from observed_elevations import DETAILS
from roof_studies import GREEN_MEMBRANES, TOUR
from service_roofs import SLOPED_ROOFS
from signs import SIGNS, building_signs, sign_atlas
from site_model import site_meshes
from site_paths import path_lines


def exterior_clearances(walking, snapshot, features, campus):
    routes = path_lines(walking, snapshot, features, campus)
    obstacles = [
        geometry
        for _, props, geometry in features
        if props["kind"] in {"building", "water"}
    ]
    open_space = campus.difference(union_all(obstacles))
    return open_space, open_space.difference(routes.buffer(0.6)), routes


def build_detail(*, compact_positions=False, overview=False):
    snapshot = json.loads((DATA / f"{PREFIX}.geojson").read_text(encoding="utf-8"))
    context = json.loads((DATA / "site-context.geojson").read_text(encoding="utf-8"))
    metadata = snapshot["metadata"]
    features, origin = load_footprints(snapshot)
    project, _ = local_projection(metadata["originWgs84"], metadata["projectedCrs"])
    walking = json.loads((DATA / "walking-network.json").read_text(encoding="utf-8"))
    footprints = {id_: footprint for id_, _, footprint in features}
    exterior_space, ground_clearance, paths = exterior_clearances(
        walking, snapshot, features, footprints["campus"]
    )
    frontage = {
        id_: footprints[target].representative_point()
        for id_, target in {
            "N1": "N2",
            "N2": "emerald-pond",
            "N3": "emerald-pond",
            "N4": "emerald-pond",
            "N6": "N7",
            "N8": "N7",
            "N9": "N7",
            "N10": "N16",
            "N11": "N16",
            "N12": "N15",
            "N13": "N16",
            "N14": "N15",
            "N15": "N16",
            "N16": "emerald-pond",
            "N19": "learning-garden",
            "N20": "N19",
            "S2-parking": "S1",
            "S4-11-floors": "learning-garden",
            "S6": "S5",
            "S8": "S5",
            "S9": "S5",
            "S14": "sports-field",
            "S15": "learning-garden",
        }.items()
    }
    for id_ in ("N7", "S3"):
        node = walking["nodes"][str(walking["reviewedApproaches"][id_]["node"])]
        frontage[id_] = project(Point(node["lon"], node["lat"]))
    entry_targets = {
        id_: footprints[entry.target].representative_point()
        if entry.target
        else frontage[id_]
        for id_, entry in ENTRIES.items()
    }
    # The registered atlas shows two circular bays alongside the taller straight wing.
    s9_wings = (
        (Point(-22.044, -283.654).buffer(8.6, quad_segs=16), 6 / 11),
        (Point(-22.8, -265.8).buffer(5.1, quad_segs=14), 5 / 11),
    )
    s9_tier = height_break("S9", footprints["S9"]).upper
    if any(
        not footprints["S9"].covers(wing)
        for wing in (s9_tier, *(outline for outline, _ in s9_wings))
    ):
        raise ValueError("S9 upper volumes leave the mapped footprint")
    atlas = "https://bgm.kmutt.ac.th/MapNavi/"
    model_ids = {id_ for id_, props, _ in features if props["kind"] == "building"}
    if OBSERVED.keys() != model_ids:
        raise ValueError(
            f"Exterior profiles and footprints disagree: {OBSERVED.keys() ^ model_ids}"
        )
    glb = Glb(
        metadata["attribution"],
        compact_normals=True,
        compact_positions=compact_positions,
    )
    if not SIGNS.keys() <= model_ids:
        raise ValueError("Sign references an unknown building")
    atlas_letters = None if overview else sign_atlas(glb)
    shared = party_heights(features)
    buildings, landscape = [], []
    for id_, props, footprint in features:
        if props["kind"] != "building":
            continue
        code = props["code"]
        name = f"{code} | {props['nameEn']}"
        west, south, east, north = footprint.bounds
        margin = 7 if id_ == "S14" else 4
        transform = glb.mesh_coordinates(
            (west - margin, -1, -north - margin),
            (east + margin, props["heightM"] + 4, -south + margin),
        )
        massing = height_break(id_, footprint)
        plaques, signage = (
            ([], [])
            if overview
            else building_signs(
                glb,
                id_,
                code,
                footprint,
                frontage.get(id_),
                entry_targets.get(id_),
                footprints,
                exterior_space,
                ground_clearance,
                atlas_letters,
                round_wall=s9_wings[0][0] if id_ == "S9" else None,
            )
        )
        mesh = glb.append(
            "meshes",
            {
                "name": name,
                "primitives": [
                    *facade_mesh(
                        glb,
                        id_,
                        props,
                        footprint,
                        frontage.get(id_),
                        entry_target=entry_targets.get(id_),
                        shared=shared,
                        exterior_space=exterior_space,
                        ground_clearance=ground_clearance,
                        round_wings=s9_wings if id_ == "S9" else (),
                        upper_wing=massing.upper if massing else None,
                        podium_floors=massing.lower_floors if massing else 3,
                        overview=overview,
                    ),
                    *plaques,
                ],
            },
        )
        extras = {
            "featureId": id_,
            **props,
            "facadeBasis": "complex-reference"
            if id_ == "S2-seminar" or code == "S4"
            else "photo-informed",
            "facadeSource": f"{atlas}{code}.html",
            "facadeScope": "Observed elevations only; remaining sides and roofs are estimates.",
            "viewRecord": f"data/exterior-views.csv#{id_}",
            "finishBasis": "Approximate sill, glazing, roof flashing, paint, weathering and fittings. Street-level window boxes simulate depth without reproducing room layouts. Materials named Illustrative service are inferred roof equipment, not an inventory.",
            "joineryBasis": "Profiled window rims and projecting mullions on existing openings; section sizes are visualization estimates.",
        }
        if id_ == "N9":
            extras["exteriorDetails"] = {
                "observed": [
                    "stacked ventilation panels",
                    "projecting curved curtain-wall grid",
                    "continuous floor-edge fascias",
                ],
                "source": "https://fibo.kmutt.ac.th/about/new-building/",
                "dimensionBasis": "Photo-interpreted; not field-measured.",
            }
        elif id_ == "N11":
            extras["exteriorDetails"] = {
                "observed": [
                    "upper entry-elevation louvres",
                    "bracing behind the upper screen",
                ],
                "source": "https://bgm.kmutt.ac.th/MapNavi/N11.html",
                "dimensionBasis": "Photo-interpreted visible entry elevation only; not field-measured.",
            }
        if id_ in {"N10", "N13", "N20", "S14"}:
            extras["exteriorDetails"] = {
                "observed": {
                    "N10": [
                        "three-level glazed entry",
                        "inset side stair",
                        "white stair portal frames",
                    ],
                    "N13": [
                        "curved white roof-edge trellis",
                        "continuous upper louvres",
                        "service shutter bays",
                        "hanging climbers",
                    ],
                    "N20": ["deep sun fins with sloping lower returns"],
                    "S14": [
                        "two-chord triangulated entrance space frame",
                        "tall round entrance columns",
                    ],
                }[id_],
                "source": f"{atlas}{code}.html",
                "dimensionBasis": "Photo-interpreted dimensions and placement; vegetation is illustrative, not surveyed.",
            }
        if id_ in DETAILS:
            extras["exteriorDetails"] = {
                "observed": DETAILS[id_],
                "source": f"{atlas}{code}.html",
                "dimensionBasis": "Photo interpretation of the visible elevation. Dimensions and alignment are approximate.",
            }
        if signage:
            extras["signage"] = signage
        if id_ in AERIAL_DETAILS:
            frame, features_seen = AERIAL_DETAILS[id_]
            extras["roofDetails"] = {
                "observed": features_seen,
                "source": f"{TOUR}#media-index={frame}",
                "dimensionBasis": "Visible form reconstructed at approximate size and placement.",
            }
        if massing:
            extras.update(massing.metadata())
        if id_ in ENTRIES:
            extras["entryBasis"] = (
                "Observed facade type with approximate dimensions and position."
            )
        if id_ in ROOF_VIEWS:
            camera, note = ROOF_VIEWS[id_]
            extras.update(roofSource=f"{TOUR}#media-index={camera}", roofBasis=note)
        if id_ in SLOPED_ROOFS:
            extras["roofBasis"] = (
                f"Atlas photo shows a {SLOPED_ROOFS[id_][0]} roof. Pitch and overhang are estimated."
            )
        if id_ in GREEN_MEMBRANES:
            extras.update(
                roofSource=f"{TOUR}#media-index=104",
                roofBasis="Green membrane visible in aerial panorama. Surface colour is photo-interpreted, not calibrated.",
            )
        if id_ == "S14":
            extras.update(
                roofSource=f"{TOUR}#media-index=105",
                roofBasis="Barrel-vault gym roof and KMUTT lettering visible in camera 105. Span, rise, springing and annex levels are estimates.",
            )
        if id_ == "N16":
            extras.update(
                podiumFloors=PODIUM_FLOORS,
                massingBasis="Six podium levels documented by SoA+D. Tower setbacks interpreted from photos.",
                publishedTotalHeightM=70.75,
                publishedTotalHeightDatum="Includes basement and rooftop.",
                roofBasis="Published photographs show fixed solar arrays. Model layout and dimensions are estimated.",
                roofSource=SOLAR_STUDY,
            )
        elif id_ == "S9":
            extras["massingBasis"] = (
                "Two approximate round wings at six and five levels. The taller straight wing uses eleven visible tiers including ground level, not a surveyed height."
            )
        if overview:
            extras.pop("joineryBasis")
            extras["finishBasis"] = (
                "Campus distance. Flat panes and baked vertex colours. Fine fittings and lettering omitted."
            )
        buildings.append(
            glb.append(
                "nodes", {"name": name, "mesh": mesh, **transform, "extras": extras}
            )
        )
    glb.mesh_coordinates()
    for name, primitives in site_meshes(
        glb, features, context, project, landscape, paths, overview=overview
    ):
        if primitives:
            mesh = glb.append("meshes", {"name": name, "primitives": primitives})
            landscape.append(
                glb.append(
                    "nodes",
                    {
                        "name": name,
                        "mesh": mesh,
                        "extras": {
                            **(
                                {
                                    "placement": "Illustrative layout, not surveyed. See references/README.md for campus and court photographs."
                                }
                                if name
                                in {
                                    "Site furniture",
                                    "Learning Garden frames",
                                    "Pond edging",
                                    "Drive paint",
                                    "Planted areas and ponds",
                                }
                                else {}
                            ),
                            "castsShadow": name
                            in {
                                "Site furniture",
                                "Learning Garden frames",
                                "Aerial study courts and goals",
                            },
                            **(
                                {
                                    "source": ATHLETICS_SOURCE,
                                    "dimensionBasis": "Visible court and goal placement interpreted from the aerial photograph.",
                                }
                                if name == "Aerial study courts and goals"
                                else {}
                            ),
                        },
                    },
                )
            )
    glb.append(
        "scenes",
        {
            "name": "KMUTT Bangmod exterior study",
            "nodes": [
                glb.append("nodes", {"name": "Buildings", "children": buildings}),
                glb.append("nodes", {"name": "Campus grounds", "children": landscape}),
            ],
            "extras": {
                **metadata,
                "originUtmMetres": origin,
                "axes": "+X east, +Y up, -Z grid north",
                "detailBasis": "Photo-informed exterior profiles, recessed openings and balcony geometry with estimated dimensions. Roads and paths from OpenStreetMap.",
            },
        },
    )
    if overview:
        scene = glb.doc["scenes"][0]
        scene["name"] = "KMUTT Bangmod overview"
        scene["extras"]["detailBasis"] = (
            "Intermediate LOD with simplified planting, flat glazing and untextured surfaces."
        )
    return glb.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for suffix, compact in (("detail", False), ("web", True), ("overview", True)):
        output = MODELS / f"{PREFIX}-{suffix}.glb"
        result = build_detail(compact_positions=compact, overview=suffix == "overview")
        if args.check:
            if not output.exists() or output.read_bytes() != result:
                parser.exit(1, f"Stale model: {output.name}\n")
        else:
            output.parent.mkdir(exist_ok=True)
            output.write_bytes(result)
        print(f"{output.name}: {len(result):,} bytes")


if __name__ == "__main__":
    main()
