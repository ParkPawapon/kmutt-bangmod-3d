"""Campus grounds from mapped paths and documented schematic landscaping."""

from collections import defaultdict

from shapely import set_precision, union_all
from shapely.geometry import LineString, Point, shape

from athletics_details import football_goals, painted_courts
from entries import ENTRIES, select_entry_wall
from facades import paint, solid
from geometry import Surface
from planting import ApproachTree, plant
from site_details import amenities, learning_garden, paint_drives
from wall import Wall


def surface_mesh(glb, label, layers):
    surfaces = defaultdict(Surface)
    for geometry, y, color in layers:
        if not geometry.is_empty:
            solid(surfaces[color], set_precision(geometry, 0.001), y - 0.025, y)
    return [
        glb.primitive(surface, paint(glb, f"{label} #{color}", color))
        for color, surface in surfaces.items()
        if surface.indices
    ]


def track_lines(track):
    lines = []
    for step in range(1, 7):
        inset = track.buffer(-step * 1.15)
        if not inset.is_empty:
            lines.append(inset.boundary.buffer(0.045))
    return union_all(lines)


def field_lines(field):
    corners = list(field.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b, c, d = (complex(*p) for p in corners)
    if abs(b - a) < abs(d - a):
        a, b, c, d = b, c, d, a
    center = (a + c) / 2
    long, short = (b - a) / 2, (d - a) / 2

    def line(points):
        world = [center + long * x + short * y for x, y in points]
        return LineString([(p.real, p.imag) for p in world])

    features = [
        line(
            [(-0.94, -0.88), (0.94, -0.88), (0.94, 0.88), (-0.94, 0.88), (-0.94, -0.88)]
        ),
        line([(0, -0.88), (0, 0.88)]),
        Point(center.real, center.imag).buffer(9.15, quad_segs=28).boundary,
    ]
    for side in (-1, 1):
        for depth, width in ((0.3, 0.52), (0.105, 0.25)):
            end, inside = 0.94 * side, (0.94 - depth) * side
            features.append(
                line([(end, -width), (inside, -width), (inside, width), (end, width)])
            )
    return union_all(features).buffer(0.065).intersection(field)


def site_meshes(
    glb, footprints, raw_context, project, landscape, paths, *, overview=False
):
    objects = {id_: geom for id_, _, geom in footprints}
    campus = objects["campus"]
    buildings = union_all(
        [geom for _, props, geom in footprints if props["kind"] == "building"]
    )
    water = union_all(
        [geom for _, props, geom in footprints if props["kind"] == "water"]
    ).difference(buildings.buffer(0.25))
    green = union_all(
        [geom for _, props, geom in footprints if props["kind"] == "green"]
    )
    track, field = objects["running-track"], objects["sports-field"]
    lines, mapped_trees = defaultdict(list), []
    drives = []
    for feature in raw_context["features"]:
        props = feature["properties"]
        geom = project(shape(feature["geometry"]))
        if props["kind"] == "tree":
            mapped_trees.append(geom)
        else:
            name = "road" if props["kind"] == "service" else "walk"
            if name == "road" and props["widthM"] == 5.1:
                drives.append(geom)
            lines[name].append(geom.buffer(props["widthM"] / 2, quad_segs=3))
    clear = campus.difference(union_all([buildings, water, track]))
    road = union_all(lines["road"]).intersection(clear)
    # The generic service-road buffer runs right into the library. Keep its
    # centreline intact and clip only the surface, leaving a paved approach.
    atlas = Wall(
        *select_entry_wall(
            objects["N10"],
            objects[ENTRIES["N10"].target].representative_point(),
            mapped_approach=False,
        )
    )
    apron = atlas.band(0.05, atlas.length - 0.05, 0, 1.34).intersection(clear)
    road = road.difference(apron)
    walks = union_all(lines["walk"]).intersection(clear).difference(road)
    usable = campus.buffer(-4.6).difference(
        union_all(
            [
                buildings.buffer(4.6),
                water.buffer(4.7),
                track.buffer(5),
                road.buffer(3),
                walks.buffer(2.4),
            ]
        )
    )
    platform = Surface()
    solid(platform, campus, -1.8, 0)
    yield (
        "Campus platform",
        [glb.primitive(platform, paint(glb, "Campus ground", "a9a69a"))],
    )
    yield (
        "Mapped drives and footways",
        surface_mesh(
            glb,
            "Paving",
            [
                (road, 0.042, "656d6d"),
                (walks, 0.049, "c4bdab"),
                (apron, 0.055, "bfb8a8"),
                (
                    road.buffer(0.22)
                    .intersection(clear)
                    .difference(road)
                    .difference(walks)
                    .difference(apron),
                    0.074,
                    "aaa79d",
                ),
            ],
        ),
    )
    verge = clear.difference(walks).difference(road).difference(apron)
    if not overview:
        yield (
            "Drive paint",
            paint_drives(glb, drives, road, verge.difference(apron.buffer(3.55))),
        )
    free = (
        verge.difference(buildings.buffer(2.8))
        .difference(paths.buffer(0.85))
        .difference(water.buffer(0.65))
    )
    furniture, sites = amenities(glb, track, free, walks)
    yield "Site furniture", furniture
    frames, garden = learning_garden(glb, clear.difference(road), walks, paths, sites)
    yield "Learning Garden frames", frames
    meadow = usable.difference(paths.buffer(2)).buffer(1.65, quad_segs=2)
    planted = union_all(
        [meadow, green, water.buffer(4.0), track.buffer(2.3)]
    ).intersection(clear)
    # Allow for paved forecourts in front of the modeled central doors.
    # These strips are surface finishes only, never routing or entrance data.
    arrivals = union_all(
        [
            LineString([(-56, -97), (-55, -72)]).buffer(2.7),
            LineString([(60, 338), (90, 321)]).buffer(3.25),
            LineString([(-24.5, 111), (-24.4, 83)]).buffer(3.15),
            LineString([(10.4, 102.5), (11, 87)]).buffer(3.65),
            LineString([(-203, -91.5), (-183, -91.5)]).buffer(3.25),
        ]
    )
    planted = (
        planted.difference(road)
        .difference(walks)
        .difference(water)
        .difference(arrivals)
    )
    shore = (
        water.buffer(0.38, quad_segs=3)
        .intersection(clear)
        .difference(road)
        .difference(walks)
    )
    yield "Pond edging", surface_mesh(glb, "Stone terrace", [(shore, 0.135, "989a8f")])
    yield (
        "Planted areas and ponds",
        surface_mesh(
            glb,
            "Ground cover",
            [
                (
                    planted,
                    0.034,
                    "728553",
                ),
            ],
        )
        + [
            glb.primitive(
                surface,
                paint(glb, "Pond water", "225557", metallic=0.22, roughness=0.14),
            )
            for surface in [water_surface(water)]
        ],
    )
    yield (
        "Athletics field and running lanes",
        surface_mesh(
            glb,
            "Sports surfaces",
            [
                (track, 0.043, "9f5140"),
                (field, 0.057, "597d43"),
                (track_lines(track).difference(field), 0.063, "d8c8b3"),
                (field_lines(field), 0.067, "dce0c9"),
            ],
        ),
    )
    courts, court_lines = painted_courts(track, field)
    goal, net = football_goals(field)
    yield (
        "Aerial study courts and goals",
        surface_mesh(
            glb,
            "Court finish",
            [
                (courts.buffer(0.16), 0.067, "c8beb2"),
                (courts, 0.076, "467b9b"),
                (court_lines, 0.084, "eeeae0"),
            ],
        )
        + [
            glb.primitive(goal, paint(glb, "Goal frame", "e0e3d9", metallic=0.2)),
            glb.primitive(net, paint(glb, "Goal net", "bfc8b7")),
        ],
    )
    # Keep the forecourt of the S15 hall and FIBO's approach open.
    forecourts = union_all(
        [
            LineString([(-56, -97), (-52, -59)]).buffer(7),
            LineString([(45, 333), (78, 311)]).buffer(6),
        ]
    )
    # Atlas N10 and FIBO show trees framing the approach. The offsets are
    # illustrative and kept apart from the single mapped tree.
    framed = [
        ApproachTree("N10", Point(2.9, 96), 1.22, 1.34),
        ApproachTree("N10", Point(18, 96.6), 1.22, 1.34),
        ApproachTree("N9", Point(66, 335), 0.85, 0.89),
    ]
    protected = (
        clear.difference(paths.buffer(1.3))
        .difference(road.buffer(1))
        .difference(walks.buffer(0.6))
        .difference(union_all(sites).buffer(1.2))
    )
    if not all(protected.covers(tree.point) for tree in framed):
        raise ValueError("An approach planting conflicts with the site")
    landscape.extend(
        plant(
            glb,
            usable.difference(forecourts)
            .difference(paths.buffer(1.3))
            .difference(union_all(sites).buffer(2.6)),
            green.buffer(2.0),
            mapped_trees,
            arrivals.buffer(1.2).union(garden.buffer(2.8)),
            framed,
            overview=overview,
        )
    )


def water_surface(water):
    surface = Surface()
    solid(surface, water, 0.015, 0.06)
    return surface
