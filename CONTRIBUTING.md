# Working on the campus model

A useful correction can be as small as the depth of a canopy. Include the building’s `featureId`, the side you saw, and the date of the observation. For a measurement, include the units and both endpoints. A photo taken from the same angle as one of the [renders](previews/README.md) makes a change easier to check.

Only attach photographs you can share. Include the photographer, date, source and license. If the rights are unclear, link to the original. Check for faces, license plates and personal information before uploading.

## Where to make a change

| Part | Source |
| --- | --- |
| Building names, heights and footprints | [GeoJSON](data/kmutt-bangmod.geojson) · [Field guide](data/README.md) |
| Split heights for N7 and S3 | [massing.py](src/massing.py) |
| Walls, openings, glazing and screens | [facades.py](src/facades.py) · [wall.py](src/wall.py) · [observed_elevations.py](src/observed_elevations.py) |
| Entrances, signs and structures | [entries.py](src/entries.py) · [entry_fittings.py](src/entry_fittings.py) · [signs.py](src/signs.py) · [exterior_features.py](src/exterior_features.py) |
| Learning Exchange and roof details | [lx_exterior.py](src/lx_exterior.py) · [roof_studies.py](src/roof_studies.py) · [roof_profiles.py](src/roof_profiles.py) · [aerial_details.py](src/aerial_details.py) · [service_roofs.py](src/service_roofs.py) |
| Folded edges, entrance steps, low planting and S15 roof sheets | [streetscape.py](src/streetscape.py) · [entries.py](src/entries.py) |
| Campus-distance meshes and tree batching | [overview.py](src/overview.py) |
| Trees, courts and path clearances | [site_model.py](src/site_model.py) · [athletics_details.py](src/athletics_details.py) · [site_paths.py](src/site_paths.py) |
| Sills, roof hardware and entrance framing | [construction.py](src/construction.py) · [wall.py](src/wall.py) |
| Surface finishes, trees, path lighting and seats | [finishes.py](src/finishes.py) · [material_maps.py](src/material_maps.py) · [planting.py](src/planting.py) · [site_details.py](src/site_details.py) |

## Inspect a surface

For a material change, match the repeat size in `SUBSTRATES` to the physical spacing in metres. Keep colour in sRGB. Normal maps and packed roughness (green) and metallic (blue) channels use linear data. The standalone exporter expands the compact tangent frames to float32. Check the same part in the campus and standalone files before publishing.

To check a sign, start with the photo linked in the building’s `signage` metadata. If the letters move, update the sign atlas and render a view from the footpath. The Blender verifier samples the wall panels for obstructions within 1.8 metres. It cannot tell whether a tree or another building blocks the sign from farther away.

## Rebuild the models

Use 64-bit Python 3.14. From the repository root, create a virtual environment.

```sh
python -m venv .venv
```

Use a fresh environment when upgrading from v1.4.0 or earlier. Installing the new requirements alone leaves previously installed packages in place. The current toolchain uses Skia for image processing and HarfBuzz for sign lettering.

Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS or Linux. Install the pinned wheels and run the checks.

```sh
python -m pip install --only-binary=:all: --require-hashes -r requirements.txt
python check.py
```

The checks rebuild the exports in memory, compare them byte for byte and check the geometry, photo credits and references. They run offline after installation. Windows x64 is the reference platform. Native geometry libraries on other platforms can produce slightly different binary output.

After changing source files, run the following commands. These commands regenerate the campus exports and the field guide, then check both.

```sh
python src/build.py
python src/build_detail.py
python src/fieldwork.py
python src/view_guide.py
python -m unittest discover -s tests
python check.py
```

The detailed, overview and web GLBs use `KHR_mesh_quantization`. Decoded web positions must stay within 2 mm of the corresponding detailed model vertices. That figure measures compression error only. Physical dimensions still need a survey.

## Export individual buildings

Use a fresh directory for each selection. The exporter writes one file per selected ID and replaces the placement manifest. Omit the IDs to generate the complete pack.

```sh
python src/export_buildings.py --output dist/pair N16 S4-11-floors
python src/export_buildings.py --output dist/buildings
```

The exporter reads the detailed master, removes unused materials and images, and expands compressed normals for readers without KHR_mesh_quantization. Its output is independent of edits made to the Blender scene. Each building keeps its source metadata. See the [placement guide](data/README.md#placing-individual-buildings).

## Edit sign lettering

The generator uses a [packed lettering sheet](src/sign-atlas.png). Ordinary geometry changes do not require system fonts or text shaping libraries. Changes to sign text, ink, aspect ratio, layout or fonts require a new sheet. Keep the PNG and its [fingerprint](src/sign-atlas.json) together.

```sh
python src/signs.py
python src/build_detail.py
```

The sign editor uses the bundled Outfit and Noto Sans Thai fonts. HarfBuzz places the glyphs, including stacked Thai marks, before Skia draws the atlas. Check the line breaks and ink bounds in the generated PNG before rebuilding the scenes.

## Edit the foliage cutout

The [leaf texture](src/leaf.png) retains the original alpha mask from the v1.4.0 model. To draw a new cutout, edit [the branching pattern](src/leaf.py) and run `python src/leaf.py`. This replaces the PNG. Rasterization at the leaf edges can change. Rebuild the GLBs and Blender scenes after replacing either texture.

## Check a corner in photographs

Choose one visible point such as the end of a parapet. Record the same point in at least two calibrated images with useful parallax. Keep a third camera out of the fit to check the result. Use [the test fixture](tests/test_photo_control.py) only for the JSON structure. Its imaginary cameras are unrelated to any campus building.

```sh
python src/photo_control.py dist/corner.json --max-pixels 2
```

Give the record a campus `featureId`, a `fit` list of observations and a single independent `check` observation. Optionally supply `modelENUmetres` for the corresponding point on the model. Each observation contains the following fields.

| Key | Value |
| --- | --- |
| `image` | Unique image identifier |
| `imageSize` | Width and height in pixels |
| `pixel` | Undistorted image coordinates [u, v] from the top left, v increasing downwards |
| `projection` | Three rows of four numbers, the positive-depth pinhole matrix K[R\|t] from local east, grid north, up in metres to the image |

The [coordinate guide](data/README.md#coordinates) defines the origin. Obtain the camera calibration and scale independently. The proposed path positions have no calibration. The tool fits the point by least squares on the viewing rays and projects it into each image. It rejects duplicate views, small ray separation, negative depth or excessive pixel error. Choose the tolerance from the image resolution and marking uncertainty. The example uses two pixels. Pixel agreement alone cannot establish the survey accuracy of a height. Check an independent measured length and include source dates before changing dimensions. This tool leaves all model and source records untouched.

## Update the exterior study

Edit the projection and trim in `src/elevation_profiles.py` and the roof sections in `src/roof_profiles.py`. Update `data/exterior-views.csv` when a view changes. For an additional university photograph, append the publisher, page, file link, dimensions and checksum to `data/photo-sources.csv`. Keep the original on the publisher’s site. Mark distant or obscured references with a leading `~`.

Run `python src/view_guide.py` to refresh the local guide. Open it alongside the elevation sheets and check the building IDs. After rebuilding the daylight scene, render all twelve study angles with this command.

```sh
blender --background --factory-startup --disable-autoexec models/kmutt-bangmod.blend --python-exit-code 1 --python blender/render_studies.py -- --output dist/studies
```

## Build the Blender scene

Use Blender 4.5 LTS. Replace `blender` with its full executable path if necessary. Keep hand-edited scenes in a separate file. This step imports the GLB into a fresh scene.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/render.py -- --model models/kmutt-bangmod-detail.glb --output dist --scene-only
blender --background --factory-startup --disable-autoexec dist/kmutt-bangmod.blend --python-exit-code 1 --python blender/verify_render_scene.py -- --model models/kmutt-bangmod-detail.glb
```

To verify the included scene, use `models/kmutt-bangmod.blend` in the second command. For a single preview, use the name of a file in the [gallery](previews/README.md) without its extension.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python blender/render.py -- --model models/kmutt-bangmod-detail.glb --output dist --preview --view bangmod-lx-plaza
```

Rendering defaults to CPU. Supported NVIDIA devices can use `--device OPTIX` or `--device CUDA`. Omit `--preview --view bangmod-lx-plaza` to render all 19 cameras and save the scene. For the five elevation sheets, run [render_elevations.py](blender/render_elevations.py) with the same model and output arguments. The full elevation sheets take more memory than the individual scenes. Run one render job at a time on an 8 GB graphics card. The sheets in the gallery used `--device OPTIX --optix-denoise`. Omit `--optix-denoise` to use Blender’s default denoiser.

## Before opening a pull request

- Show the building ID, evidence and a before-and-after view from the same camera. Distinguish measured dimensions from visual estimates.
- If the detailed GLB changed, verify the rebuilt Blender scene before replacing `models/kmutt-bangmod.blend`. Update affected previews. Describe any hand edits that the generator cannot reproduce.
- Run `python check.py --release` and `python -m unittest discover -s tests`. The release check reads the compressed Blender file and verifies its source hash and the preview images. Open the scene in Blender for a visual check.
- Keep local paths, credentials and unpublished material out of commits. Report sensitive issues through [the private reporting channel](SECURITY.md).


## Render a close-up

Use a name from [the study views](blender/render_studies.py) or omit `--view` to render all twelve from the saved daylight scene.

```sh
blender --background --factory-startup --disable-autoexec models/kmutt-bangmod.blend --python-exit-code 1 --python blender/render_studies.py -- --output dist/studies --view research-deck
```

## Render the two lighting studies

The daylight scene and the campus overview use the [solar calculation](blender/solar.py) at the model origin for 19 November 2026, 09:30 ICT. The [NOAA approximation](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) gives geometric elevation and azimuth, corrected here for grid north. Sky strength and exposure are artistic choices. The architectural studies use individual light directions to make openings readable. The dusk scene is illustrative.

Use `--gallery` in place of `--scene-only` to render the 19 daylight views at 3840 × 2560 with adaptive sampling. The saved studio scene uses 96 samples. For the evening study, load the saved daylight model and use the commands below. Add `--preview` to the first command for a quick render without writing a scene.

```sh
blender --background --factory-startup --disable-autoexec models/kmutt-bangmod.blend --python-exit-code 1 --python blender/dusk.py -- --output dist/evening
blender --background --factory-startup --disable-autoexec dist/evening/kmutt-bangmod-dusk.blend --python-exit-code 1 --python blender/verify_render_scene.py -- --model models/kmutt-bangmod-detail.glb
```

The window shader reads the `Evening windows` face-corner colour attribute. The light pattern is seeded by building, approximate bay and floor. The lamp objects live in the Path lighting collection. Edit either scene locally without changing the other. When updating the detailed GLB, rebuild and verify both scenes.
