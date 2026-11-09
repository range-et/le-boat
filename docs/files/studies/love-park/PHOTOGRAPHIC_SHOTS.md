# Cycles photographic shots

These views use composed cameras, depth of field, daylight and soft area fill.
The lighting is art-directed. It does not represent measured site illumination.
The wind geometry remains separate.

## Files

- `source/love_park_photographic_studies_v009.blend`: editable scene with three photographic setups.
- `renders/photographic/01_across_the_pond.png`: low view across the water towards the towers.
- `renders/photographic/02_park_in_the_city.png`: elevated view of the pond within the city.
- `renders/photographic/03_red_glass_and_water.png`: close view of the modeled glass mosaic edge.
- `photographic_shots.json`: camera, framing, exposure and lighting notes.

Each setup is a named Blender scene.
The geometry is shared, while cameras and lighting are independent.
A short rim section has individual glass tiles for the close view.
Tile dimensions, materials and small details are visual approximations.

## Render settings

Blender 5.2.3, Cycles, Metal GPU where available.
Final settings use up to 256 samples, adaptive sampling at 0.008, and denoising.
The output uses AgX, 16-bit RGB PNG and approximately 2,560-pixel image width.
The native file preserves the full-resolution settings.

Sources and attribution remain in `SOURCES.md`.
Contains information licensed under the Open Government Licence – Toronto.
© OpenStreetMap contributors, ODbL 1.0.
