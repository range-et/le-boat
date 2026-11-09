# 003 — Modeling Love Park

November 8, 2026 · Environment model

The first Blender environment is built from Toronto’s 2025 building massing and aerial imagery, with OpenStreetMap park data.
It has separate scenes for renders and wind-study geometry.
The pond outline follows the aerial image, with an island, red edge and approximate planting.

The render scene contains 44 detailed nearby City building meshes and simpler wider context.
The wind set contains 1,164 closed building blocks, about 33,000 faces, and a separate pond target.
Both use metre units and the same geographic origin.
No wind simulation has run yet.

cad-git now stores separate render and wind histories.
The source images, native shader library and source notes are registered as assets.
The model is open in Blender for inspection.
Facade materials, vegetation, fixtures and lighting still include approximations.

AI use: Codex prepared the source data, Blender scripts, renders and history records.

[Scene files and working notes](../studies/love-park/README.md) · [Sources and attribution](../studies/love-park/SOURCES.md)

![First Love Park environment render](../studies/love-park/renders/park_aerial_v004.png)

Contains information licensed under the Open Government Licence – Toronto.
© OpenStreetMap contributors, ODbL 1.0.
