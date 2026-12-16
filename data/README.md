# Building data

Start with [the catalog](kmutt-bangmod.csv). Use `featureId` to look up the same object in GeoJSON (`features[].id`), glTF (`node.extras.featureId`), Blender (Custom Properties) and the [camera index](../references/tour.json). A campus code can identify more than one object. For example, `S4` covers four wings and `S4-11-floors` selects the tallest one.

| File | Contents |
| --- | --- |
| [kmutt-bangmod.geojson](kmutt-bangmod.geojson) | Source footprints, campus boundary, planting areas, ponds, field and track. Edit geometry and height evidence here. |
| [site-context.geojson](site-context.geojson) | Road and path centerlines and the mapped tree used for the grounds. |
| [walking-network.json](walking-network.json) | OpenStreetMap nodes and ways used to keep signs, columns and steps clear of paths, and to orient entrances at N7 and S3. |
| [kmutt-bangmod.csv](kmutt-bangmod.csv) | Spreadsheet catalog, encoded as UTF-8 with a byte order mark. |
| [buildings.json](buildings.json) | Building records with upstream IDs, nested sources and versions where available. |
| [tour.json](../references/tour.json) | Exterior viewpoints from the KMUTT Bangmod Virtual Tour, indexed by building. |

The generator replaces the CSV and buildings.json on each build. The original Thai names remain in `nameTh` alongside English names in `nameEn`.

## Coordinates

GeoJSON uses WGS84 **longitude, latitude**. The generator projects coordinates to UTM zone 47N (EPSG:32647), then subtracts the projected origin at `[100.49385, 13.65145]`. Units are metres, with a local ground plane at zero.

| Frame | East | Grid north | Up |
| --- | --- | --- | --- |
| GLB | +X | −Z | +Y |
| Blender | +X | +Y | +Z |

## Reading the height fields

`heightM` is the modeled height in metres. `footprintAreaM2` is the horizontal area of the footprint in square metres. For the outline and any adjustments to it, check `footprintBasis`, `footprintSources` and `footprintNote`.

| heightBasis | Objects | Evidence |
| --- | ---: | --- |
| published-levels | 7 | Published floor count |
| mapped-levels | 6 | Floor count from map data |
| at-least-levels | 11 | A source identifies a room or activity on this floor. Higher floors may exist. |
| assumed | 15 | No documented floor count in this snapshot |

Where a floor count is available, the estimate is `floorCount × floorHeightM`. The evidence is in `heightSource`. For Learning Exchange, the model uses 15 floors at 3.6 m each, giving 54 m. The [rooftop solar study](https://directivepublications.org/journal-of-environmental-and-sciences/analysis-of-solar-power-generation-system-for-green-building-prototype-in-king-mongkuts-university-of-technology-thonburi) reports 70.75 m including the basement and rooftop. The two figures use different reference levels.

## Provenance

The geographic database is available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). It draws on [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) release 2026-10-21.0, including [Microsoft](https://github.com/microsoft/GlobalMLBuildingFootprints) and [Google Open Buildings](https://sites.research.google/gr/open-buildings/). Footprints were selected, clipped and grouped, then checked against the [campus plan](https://bgm.kmutt.ac.th/MapNavi/MAPNAVI.html). See [NOTICE.txt](../NOTICE.txt) for the full credits.
