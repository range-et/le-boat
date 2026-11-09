# Love Park scene sources

The scene combines public geographic data with an authored visual reconstruction.
Source geometry and visual approximations have separate collection names and object notes.

## City of Toronto 3D Massing, 2025

Dataset: https://open.toronto.ca/dataset/3d-massing/
Catalog metadata: `data/raw/toronto_massing_metadata.json`.
Original downloads: `data/raw/massing_2025.zip` and `data/raw/multipatch_2025.zip`.
License: https://open.toronto.ca/open-data-licence/

Contains information licensed under the Open Government Licence – Toronto.
The City does not endorse this project.

The detailed scene uses 44 source multipatch objects within approximately 430 m of the park.
The wind scene uses 1,164 footprint extrusions within approximately 1,100 m.
Wind heights use `MAX_HEIGHT`, or `AVG_HEIGHT` when the maximum is zero.
The source height and footprint methods remain in each wind object's custom properties.
The dataset is context massing and can contain old, proposed, incomplete or inaccurate buildings.
A 2025 dataset label does not establish the observation date of every feature.

GDAL reads the original geodatabase vertices directly to preserve the Z coordinates.
An intermediate GeoJSON conversion discarded Z values during preparation and was rejected.
Those intermediate files are not the source for the final scenes.

## City of Toronto 2025 aerial imagery

Service: https://gis.toronto.ca/arcgis/rest/services/basemap/cot_ortho_2025_color_8cm/MapServer
Files: `data/raw/park_ortho_2025.jpg` and `context_ortho_2025.jpg`.
Matching JSON files record exact export URLs, image bounds and image sizes.
The service publishes 8 cm imagery. Resampled export resolution depends on extent and image size.
The close image covers approximately 220 m. The context image covers approximately 2,200 m.
License and attribution follow the City terms above.

The pond rim, island and planting references come from this imagery.
The rim is an interpreted trace with an estimated 0.5–1 m tracing tolerance.
This tolerance does not establish the source image's positional accuracy.
Ground texture outside the modeled park includes aerial shadows and flat images of street objects.
The close park surface uses procedural paving and planting to reduce baked shadow effects.

## OpenStreetMap

Data source: https://www.openstreetmap.org/copyright
Query and response: `data/raw/source_requests.json` and `data/raw/osm_park.json`.
© OpenStreetMap contributors. Data is available under ODbL 1.0:
https://opendatacommons.org/licenses/odbl/1-0/

The park boundary provides the paving extent.
Roads and other nearby features are retained as reference data in the processed geometry file.
The processed geographic database includes OSM-derived data and is available under ODbL 1.0.
Upstream City information retains its own source terms.
Project noncommercial terms do not replace these data licenses.
Attribution must accompany published renders or other produced works that use these sources.

## Park design references

CCxA: https://ccxa.ca/en/projects/love-park/
Waterfront Toronto: https://www.waterfrontoronto.ca/our-projects/love-park
Fact sheet: https://www.waterfrontoronto.ca/sites/default/files/2023-06/Love%20Park%20Fact%20Sheet_0.pdf

These references inform the red mosaic edge, island, planting and trellis context.
The designer's photographs are reference material. They are not included as scene textures.
A direct image download returned HTTP 403. It was not bypassed.
No Google Maps or Google Earth geometry or textures were extracted.

## Authored approximations

Facade shaders, window patterns, tree meshes, foliage, grass, trellis members, seats, pond-bed depth and daylight are approximations.
The tree positions combine aerial interpretation and approximate infill.
The sculptures and detailed park fixtures have not been reconstructed.
The scene is suitable for continued visual development, rather than a surveyed digital twin.

The water shader has decorative ripples only.
No wind, waves, wakes or vortices have been simulated.
