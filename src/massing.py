"""Photo-interpreted height breaks shared by the basic and detailed models."""

from dataclasses import dataclass

from shapely import orient_polygons
from shapely.geometry import Polygon, box

from geometry import Surface, extrude

TOUR = "https://www.kmutt.ac.th/virtual/bangmod/"
N7_LEVEL_SOURCE = "https://chem.kmutt.ac.th/2019-09-19-03-23-40/th-contract"


@dataclass(frozen=True)
class Massing:
    lower_floors: int
    upper: Polygon
    source: str
    note: str

    def metadata(self):
        return {
            "podiumFloors": self.lower_floors,
            "massingSource": self.source,
            "massingBasis": self.note,
        }


def height_break(id_, footprint):
    if id_ == "N7":
        if footprint.geom_type != "MultiPolygon" or len(footprint.geoms) != 2:
            raise ValueError("N7 requires the two reviewed mapped components")
        upper = max(footprint.geoms, key=lambda polygon: polygon.centroid.y)
        result = Massing(
            3,
            upper,
            f"{TOUR}#media-index=104",
            "Northern laboratory bar: at least ten floors documented by Chemistry. "
            "Three-level lower wing interpreted from camera 65/104 photographs. "
            "Metre heights, floor spacing and the lower-wing level count are estimates.",
        )
    elif id_ == "S15":
        # The department documents two adjoining buildings. The atlas shows
        # the lower entrance. V105 gives the relative extent of the upper roof.
        # Keep the combined outline and leave the field-side frontage low.
        _west, south, east, north = footprint.bounds
        upper = box(east - 22.5, south + 3.8, east - 2.3, north - 4.6)
        result = Massing(
            3,
            orient_polygons(upper),
            "https://chemeng.kmutt.ac.th/wp-content/uploads/2020/04/23259WedFeb2018.pdf#page=73",
            "Three and five storeys per department record. The eastern roof, "
            "setbacks and 4.1 m floor spacing are visual estimates using V105. "
            "The shared outline does not locate the internal boundary.",
        )
    elif id_ == "S9":
        result = Massing(
            3,
            orient_polygons(box(-66.5, -273.4, -30.4, -257.0)),
            "https://seem.kmutt.ac.th/wp-content/uploads/2026/02/s1-1.png",
            "Count of visible tiers in the tall wing, including ground level. "
            "The podium, height per tier and wing offsets remain approximate.",
        )
    elif id_ == "S3":
        upper = orient_polygons(footprint.intersection(box(110, -161.2, 180, -130)))
        result = Massing(
            5,
            upper,
            f"{TOUR}#media-index=123",
            "Five-level lower podium with a taller northern wing. Roof use at level "
            "five is identified by the official tour; tower split and setbacks are "
            "photo interpretations from aerial cameras 102-106, not measured dimensions.",
        )
    else:
        return None
    if (
        result.upper.geom_type != "Polygon"
        or result.upper.is_empty
        or not result.upper.is_valid
        or not footprint.covers(result.upper)
        or footprint.difference(result.upper).area < 1
    ):
        raise ValueError(f"{id_}: Invalid photo-interpreted upper footprint")
    return result


def append_surface(target, source):
    for offset in range(0, len(source.indices), 3):
        indices = source.indices[offset : offset + 3]
        target.triangle(
            tuple(source.positions[index] for index in indices),
            source.normals[indices[0]],
        )


def massing_surfaces(footprint, height, floors, massing):
    if not 0 < massing.lower_floors < floors:
        raise ValueError("Lower mass must be below the upper roof")
    base = height * massing.lower_floors / floors
    roof, walls = Surface(), Surface()
    podium = orient_polygons(footprint.difference(massing.upper))
    _, low_walls = extrude(footprint, 0, base)
    visible_roof, _ = extrude(podium, 0, base, sides=False)
    high_roof, high_walls = extrude(massing.upper, base, height)
    append_surface(roof, visible_roof)
    append_surface(roof, high_roof)
    append_surface(walls, low_walls)
    append_surface(walls, high_walls)
    return roof, walls
