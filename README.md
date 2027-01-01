# KMUTT Bangmod 3D

An editable model of the Bangmod campus of King Mongkut’s University of Technology Thonburi in Bangkok. I built it for [Reunite](https://github.com/ParkPawapon/reunite) and separated the buildings, source data and tools so you can work on a single building without setting up the app.

[Download the latest published release](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-3d.zip) · [Individual buildings](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-buildings.zip) · [Download the dataset](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-dataset.zip) · [Gallery](previews/README.md) · [Photo credits](references/README.md)

![Learning Exchange at dusk across Emerald Pond, with warm and cool windows reflected on the water](previews/lighting/bangmod-dusk.webp)

![Aerial render of the Bangmod campus, with the running track to the left and the library and lecture buildings around the ponds](previews/bangmod-campus.webp)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [Overture Maps Foundation](https://docs.overturemaps.org/attribution/), including Microsoft Global ML Building Footprints and Google Open Buildings. [Source notes](NOTICE.txt)

## Choose a file

| Task | File | What’s inside |
| --- | --- | --- |
| Edit a building or set up a shot | [Blender scene](models/kmutt-bangmod.blend) | 39 building objects, materials, daylight and 19 cameras |
| Present a view across Emerald Pond | [Dusk scene](models/kmutt-bangmod-dusk.blend) | A separate camera, window lighting, path lights and water reflections |
| Use just one building | [39 separate GLBs](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-buildings.zip) | One self-contained file per building with a local origin and a placement manifest |
| Import the detailed model | [Detailed GLB](models/kmutt-bangmod-detail.glb) | Full exterior geometry with 32-bit floating-point positions |
| Display the campus on the web | [Web GLB](models/kmutt-bangmod-web.glb) | The same triangles with compact position data |
| Orbit the campus from above | [Overview GLB](models/kmutt-bangmod-overview.glb) | 9.2 MB, 281,788 triangles, one coloured primitive per building and a single tree mesh |
| Sketch a site layout | [Massing GLB](models/kmutt-bangmod.glb) | Simple building volumes and grounds in 198 KiB |
| Look up a building | [CSV](data/kmutt-bangmod.csv) · [GeoJSON](data/kmutt-bangmod.geojson) | Names, footprints, estimated heights and their sources |

For an interactive map, start with the massing model or the overview. Load the web model for close views. All three use the same campus origin. The viewer decides when to switch. The overview keeps the building IDs, parapets, window patterns and roof silhouettes, with flat panes in place of recessed glazing. The web file keeps all 971,144 triangles of the detailed model.

## On the path to the library

![The three library steps, planted ends and inset doors under the bilingual sign](previews/studies/library-entry.webp)

The N10 approach now fits between the doors and the mapped path. At S4 the three- and four-storey wings open onto the outer courts. S15 has a three-storey base and a taller five-storey section. The [sources and assumptions](references/EXTERIOR-REFERENCES.md) explain which parts can be checked against photographs.

## Materials at street level

| S3 entrance | S4 windows | S9 research terrace |
| --- | --- | --- |
| ![Handrails, door pulls and canopy underside](previews/studies/s3-entry.webp) | ![Recessed panes on the red engineering wing](previews/studies/s4-windows.webp) | ![Panel frames and the two vessels behind the parapet](previews/studies/research-deck.webp) |

Open the daylight scene in Cycles and move the camera past a ground-floor window. The front pane reflects the sky, trees and buildings in the scene. The lining and shade sit behind it, so they shift in the frame as you move. These shallow bays suggest depth. They do not describe the rooms inside.

The detailed and web GLBs share 37 embedded images, including ten pairs of normal and metallic–roughness maps. A GLB viewer needs an environment light for sky reflections. Reflections of neighbouring geometry depend on the renderer. See [the gallery](previews/README.md) for close-ups and [the exterior notes](references/EXTERIOR-REFERENCES.md) for the evidence behind them.

## Compare a building with the photographs

After downloading and extracting the project, open [field-guide.html](references/field-guide.html) in a browser. Pick an ID to see the four elevations and the roof together. The model views work offline. The links beneath them open university photographs and panoramas. Each entry identifies a view that would help with the next revision.

| S4 and the Learning Garden | Office of the President | LX terraces |
| --- | --- | --- |
| ![White frames in front of the engineering balconies](previews/studies/garden.webp) | ![Rooftop lattice and rows of planting](previews/studies/president.webp) | ![LX roof and stepped podium](previews/studies/terraces.webp) |

For the current source snapshot, use **Code → Download ZIP** on the branch you are viewing. The release downloads above can lag behind a working branch.

## A closer look at Learning Exchange

Open `models/kmutt-bangmod.blend` in Blender 4.5 LTS. Search for `N16` in the Outliner, select the building and move the pointer back over the 3D viewport. Press **Numpad .** to frame the selection and **Numpad /** to isolate it. Without a number pad, use **View → Frame Selected** and **View → Local View → Toggle Local View**.

Compare the orange columns and curved floor edges in the [plaza photograph](https://commons.wikimedia.org/wiki/File:KMUTT_Bangmod_4.jpg) with the render below. Save edits in a new Blender file. The GLB generator reads the source geometry and Python files, so changes you make in Blender stay in your saved scene.

| Learning Exchange plaza | Library entrance | N12 and N13 roofs |
| --- | --- | --- |
| ![Plaza and orange columns](previews/bangmod-lx-plaza.webp) | ![Library glazing](previews/bangmod-n10.webp) | ![Solar panels and greenhouse](previews/bangmod-n12-n13-roofs.webp) |

## Working with individual buildings

For a single landmark, open `N16.glb` in the [building pack](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-buildings.zip). Each file uses core glTF 2.0 with metre units, embedded textures and a ground-level pivot. For a whole campus scene, use the combined GLB to share materials and tree meshes across objects.

The [placement guide](data/README.md#placing-individual-buildings) explains how to put a building back at its campus coordinates. You can also [export a selection](CONTRIBUTING.md#export-individual-buildings) from the detailed model.

## Coverage and accuracy

The model covers 35 campus codes, N1–N20 and S1–S15. S2 has separate parking and seminar buildings. S4 has four engineering wings. That gives you 20 objects in the N collection and 19 in S. The Grounds collection contains the paths, trees and athletic facilities.

I used KMUTT’s map and reference images for educational purposes only. This is an independent exterior study. The university has not verified the dimensions. Use a surveyed plan for construction or field measurements.

- **Footprints** for N5, N6, N12 and S8 are approximate outlines based on the campus plan.
- **Heights** are estimates for all 39 objects. Records or maps give floor counts or lower bounds for 27. The tall S9 wing uses an estimate from a photograph. The remaining 11 use assumed heights.
- **Roofs and rear walls** have uneven photo coverage. The [elevation sheets](previews/README.md) show what was modeled from each side.

The map snapshot dates to 4 November 2026. The roof and athletics observations date to 19 November 2026. The exterior register links to 64 images, including detail views from the university panoramas. The [view register](data/exterior-views.csv) distinguishes partial views from missing ones.

The [field guide](references/field-guide.html) pairs each model with its source links and a [list of possible camera positions](data/field-views.csv). A line of sight on the plan still needs checking on site. The [rear and roof review](data/view-audit.csv) covers the 33 previous gaps. Of the 30 rear elevations, 11 have partial evidence, 18 remain unverified and one coincides with another wing in plan. Two high views show the roof of N1. Only part of S7 is visible, and the canopy at S10 gives no reliable view of its main roof.

The detailed scenes use eight shared tree meshes. One of the 412 trunk positions comes from OpenStreetMap. The other positions, benches, lights, patches of grass, road paint and pond edging are illustrative. The lit windows show a possible evening scene. They carry no room layout or occupancy data. Roof equipment with an “Illustrative service” material is an estimate. See the [exterior notes](references/EXTERIOR-REFERENCES.md) for observations tied to a particular photo.
