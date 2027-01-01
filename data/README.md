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
| [exterior-views.csv](exterior-views.csv) | One record per object with five groups of source links, a modeling note and the next useful photograph. |
| [field-views.csv](field-views.csv) | Estimated ground camera positions in eight sectors per building. Generated from the walking network. |
| [photo-sources.csv](photo-sources.csv) | Publisher, source page, image link, original pixel dimensions and SHA-256 of each file examined. |

The generator replaces kmutt-bangmod.csv and buildings.json on each build. The original Thai names remain in `nameTh` alongside English names in `nameEn`.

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
| published-levels | 8 | Published floor count |
| mapped-levels | 6 | Floor count from map data |
| at-least-levels | 13 | A source identifies a room or activity on this floor. Higher floors may exist. |
| photo-levels | 1 | S9 tall wing only. Estimated from a photograph, including the ground floor. |
| assumed | 11 | No documented floor count in this snapshot |

Where a floor count is available, the estimate is `floorCount × floorHeightM`. The evidence is in `heightSource`. For Learning Exchange, the model uses 15 floors at 3.6 m each, giving 54 m. The [rooftop solar study](https://directivepublications.org/journal-of-environmental-and-sciences/analysis-of-solar-power-generation-system-for-green-building-prototype-in-king-mongkuts-university-of-technology-thonburi) reports 70.75 m including the basement and rooftop. The two figures use different reference levels.

## Following a view reference

In the detailed and web GLBs, split `node.extras.viewRecord` at `#`. The suffix is the `featureId` row key in the CSV. Each view field contains space-separated references.

- `A` opens the building directory entry in `tour.json` under `atlasSource`. Front means the entrance or the main public view in that directory.
- `V105` means camera 105 in the same index. Other IDs refer to `id` in `photo-sources.csv`. Photo numbers in the field guide follow the file order starting at 1.
- A leading `~` indicates a partial, distant or group view. Grounds include nearby paths, vegetation and approaches. A link documents only what is visible.
- `missing` means there is no usable view in this set. Use `needsPhoto` when planning fieldwork. A modeled rear wall can repeat the front profile without any photograph of that wall.

- `shared` means the mapped elevation abuts another volume. It counts separately from photographs.
- [view-audit.csv](view-audit.csv) records the 30 previously unverified rear elevations and three roof checks. The camera list includes unsuccessful sightlines. Use the five aspect columns in [exterior-views.csv](exterior-views.csv) for positive evidence.
- Some image links point to individual tiles in KMUTT's panoramic viewer. The `page` column opens the parent panorama. Tile links make it possible to check a detail without guessing which way to turn.

## Planning a comparison photo

The [field guide](../references/field-guide.html) lists **113 candidate views across 32 building objects**. The CSV keeps all 312 sectors. A row marked `field check` has no suitable point from this search, so its coordinates are empty. These records never count as photo evidence.

- The sector describes the side of the building. From the camera, aim along `bearingGridDeg`, measured clockwise from UTM grid north.
- `targetEastM`, `targetNorthM` and `targetUpM` are local coordinates. The aim point sits halfway up the estimated height at the first wall on the ray. `angleToModelHeightDeg` looks toward the full estimated height from an eye level of 1.6 m. A stepped roof may sit farther back.
- The planner samples mapped pedestrian routes every 2 m and looks for a clear plan distance of 4–80 m to the wall. It keeps 0.6 m away from building and water outlines. Confirm access and check for foliage, gates, parked cars and construction before taking a photo.
- A candidate position cannot calibrate a camera. Use independently measured control points for [checking a corner in photographs](../CONTRIBUTING.md#check-a-corner-in-photographs).

## Provenance

The geographic database is available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). It draws on [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) release 2026-10-21.0, including [Microsoft](https://github.com/microsoft/GlobalMLBuildingFootprints) and [Google Open Buildings](https://sites.research.google/gr/open-buildings/). Footprints were selected, clipped and grouped, then checked against the [campus plan](https://bgm.kmutt.ac.th/MapNavi/MAPNAVI.html). See [NOTICE.txt](../NOTICE.txt) for the full credits.

## Placing individual buildings

The building pack includes `placements.json`. Match each entry by `featureId`. Its `campusTranslationM` is also stored on the exported glTF node. Each file has an identity transform, with the origin at the horizontal centre of the mesh bounds at campus ground level. The centre includes projecting features such as signs and balconies.

For a Y-up glTF viewer, add the three translation values once to the imported root. In Blender, use `(x, -z, y)` after import. For UTM zone 47N, add the translated east offset to the first value in `originUtmMetres` and subtract the translated glTF Z from the second. Keep the vertical coordinate relative to campus grade. No surveyed elevation datum is provided.
