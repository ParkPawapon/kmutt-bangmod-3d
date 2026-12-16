# KMUTT Bangmod 3D

An editable model of the Bangmod campus of King Mongkut’s University of Technology Thonburi in Bangkok. I built it for [Reunite](https://github.com/ParkPawapon/reunite) and separated the buildings, source data and tools so you can work on a single building without setting up the app.

[Download the full project](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-3d.zip) · [Download the dataset](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-dataset.zip) · [Gallery](previews/README.md) · [Photo credits](references/README.md)

![Aerial render of the Bangmod campus, with the running track to the left and the library and lecture buildings around the ponds](previews/bangmod-campus.webp)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [Overture Maps Foundation](https://docs.overturemaps.org/attribution/), including Microsoft Global ML Building Footprints and Google Open Buildings. [Source notes](NOTICE.txt)

## Choose a file

| Task | File | What’s inside |
| --- | --- | --- |
| Edit a building or set up a shot | [Blender scene](models/kmutt-bangmod.blend) | 39 building objects, materials, daylight and 19 cameras |
| Import the detailed model | [Detailed GLB](models/kmutt-bangmod-detail.glb) | Full exterior geometry with 32-bit floating-point positions |
| Display the campus on the web | [Web GLB](models/kmutt-bangmod-web.glb) | The same triangles with compact position data |
| Sketch a site layout | [Massing GLB](models/kmutt-bangmod.glb) | Simple building volumes and grounds in 196 KiB |
| Look up a building | [CSV](data/kmutt-bangmod.csv) · [GeoJSON](data/kmutt-bangmod.geojson) | Names, footprints, estimated heights and their sources |

## A closer look at Learning Exchange

Open `models/kmutt-bangmod.blend` in Blender 4.5 LTS. Search for `N16` in the Outliner, select the building and move the pointer back over the 3D viewport. Press **Numpad .** to frame the selection and **Numpad /** to isolate it. Without a number pad, use **View → Frame Selected** and **View → Local View → Toggle Local View**.

Compare the orange columns and curved floor edges in the [plaza photograph](https://commons.wikimedia.org/wiki/File:KMUTT_Bangmod_4.jpg) with the render below. Save edits in a new Blender file. The GLB generator reads the source geometry and Python files, so changes you make in Blender stay in your saved scene.

| Learning Exchange plaza | Library entrance | N12 and N13 roofs |
| --- | --- | --- |
| ![Plaza and orange columns](previews/bangmod-lx-plaza.webp) | ![Library glazing](previews/bangmod-n10.webp) | ![Solar panels and greenhouse](previews/bangmod-n12-n13-roofs.webp) |

## Coverage and accuracy

The model covers 35 campus codes, N1–N20 and S1–S15. S2 has separate parking and seminar buildings. S4 has four engineering wings. That gives you 20 objects in the N collection and 19 in S. The Grounds collection contains the paths, trees and athletic facilities.

I used KMUTT’s map and reference images for educational purposes only. This is an independent exterior study. The university has not verified the dimensions. Use a surveyed plan for construction or field measurements.

- **Footprints** for N5, N6, N12 and S8 are approximate outlines based on the campus plan.
- **Heights** are estimates for all 39 objects. Records or maps give floor counts or lower bounds for 24. The remaining 15 use assumed heights.
- **Roofs and rear walls** have uneven photo coverage. The [elevation sheets](previews/README.md) show what was modeled from each side.

The map snapshot dates to 4 November 2026. The latest roof and athletics details date to 19 November 2026.
