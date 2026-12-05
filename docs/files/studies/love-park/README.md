# Love Park environment

This is the first environment model for the Le Boat build.
It supports future boat renders and geometry preparation for wind studies over the pond.

The initial environment and photographic render work is complete.
Boat design remains ahead. Initial wind setup trials and a nested-domain proposal are recorded separately.
See [STORAGE.md](STORAGE.md) for Git LFS and binary handling.

## Open the scene

- `source/love_park_environment_v004.blend`: complete project, with separate render and wind scenes.
- `source/love_park_wind_v005.blend`: wind geometry only.
- `source/love_park_materials_v003.blend`: native material library.
- `renders/`: rendered previews. The filename identifies the scene revision.

The render scene contains City building meshes, the traced pond, vegetation, materials, lights and cameras.
The wind scene contains lower-detail building blocks, a ground datum, the pond footprint and sampling-height markers.
Both use metres, with X east, Y north and Z up.
The origin is longitude −79.37982°, latitude 43.64073°.

## Photographic renders

The composed Cycles shots are in `renders/photographic/`.
`source/love_park_photographic_studies_v009.blend` preserves three camera and lighting setups.
See [PHOTOGRAPHIC_SHOTS.md](PHOTOGRAPHIC_SHOTS.md) for the images and settings.

## Wind geometry

`exports/wind_buildings.obj` contains only building obstacles.
`exports/pond_target.obj` contains the water footprint.
`exports/ground_datum.obj` contains a planar ground reference.
The pond and ground are separate from the building obstacle export.

All 1,164 building blocks pass the closed-edge topology check.
One point-touching courtyard needed a 10 mm cleanup, recorded in `scene_report.json`.
The blocks remain separate and can overlap. They have not been boolean-unioned.
A solver-specific union, discretization and domain check is still needed.

The wider building context has a radius of approximately 1.1 km.
Future cases need a wind direction, atmospheric inflow profile, domain extent and resolution appropriate to the tallest obstacles.
Ground is flat. Tree drag and terrain have not been modeled.
Wind over the pond can be studied with a rigid water-surface approximation.
Actual wind-driven water waves require an additional coupled or free-surface model.
Two Hawa setup trials have now run. Their results are unsuitable for pond wind predictions.
See the [wind study record](wind-study/README.md) for diagnostics and the proposed whole-pond method.

## Visual fidelity

The building geometry comes from City massing data.
Pond layout and planting references come from 2025 aerial imagery.
Facade materials, vegetation, lighting and small park details include approximations.
See `SOURCES.md` for source terms, attribution and remaining visual gaps.
The native files pack their image textures for portability.

## CAD-GIT

Project root: this folder.
Executable: `/Users/r2d2/Desktop/git-cad/.venv/bin/cad-git`.
The `render` and `wind` capture branches keep the scene variants separate.
USD snapshots come from explicit Blender exports.
Native saves remain ordinary `.blend` files.
Live save hooks are not attached. The Blender listener was unavailable during setup.
Main remains unset so the source variants stay available without selecting a combined assembly.

Open the history UI:

```sh
/Users/r2d2/Desktop/git-cad/.venv/bin/cad-git -p /Users/r2d2/Desktop/le-boat/studies/love-park ui
```

Check history:

```sh
/Users/r2d2/Desktop/git-cad/.venv/bin/cad-git -p /Users/r2d2/Desktop/le-boat/studies/love-park log --source blender
```

`handoff.json` records verified snapshot and asset revision IDs.
The Blender window displays the checked v004 environment scene.
The wind-only v005 file includes a regular Blender workspace for direct opening.
An unrelated untitled Blender scene was preserved under `source/preserved-ui-session/` before opening the model.

## Rebuild

Preparation used Python 3.15 with GDAL 3.13.3 and the packages in `python-environment.txt`.
CAD-GIT uses its separate existing environment.
Blender 5.2.3 generated the scenes and renders.

1. Run `scripts/love_park/fetch_sources.py` with the project Python environment.
2. Run `scripts/love_park/fetch_imagery.py`.
3. Run `scripts/love_park/extract_city_meshes.py` with a Python environment that includes GDAL.
4. Run `scripts/love_park/prepare_geometry.py` with the project Python environment.
5. Run Blender in background mode with `scripts/love_park/build_blender.py`.
6. Run Blender with `scripts/love_park/repair_wind_mesh.py` then `refine_render.py`, `finalize_preview.py`, and `save_wind_document.py` for the recorded revision sequence.

Scripts resolve the repository from their own location.
Run them from the repository root where a working directory is required.
The versioned output names describe this initial build sequence.
Choose new names before regenerating files that you want to preserve.
