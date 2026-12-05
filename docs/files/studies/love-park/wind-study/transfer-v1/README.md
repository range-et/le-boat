# New Hawa build: feasibility check

Checked November 8, 2026. Scope: determine whether the whole-pond study is now possible.

**Conclusion: the full study is still blocked.**

The installed Hawa 0.5 development build adds spatial/time-varying vector inlet transfer and sampled result-quality checks.
It is an uncommitted development update. `software.json` records the installed hashes and upstream working state.

## What was checked

A copy of example 24 ran through public Grasshopper components in Rhino on MPS.
The parent completed 60 steps. Thirteen recorded fields covered approximately 0.208 simulated seconds.
Its sampled quality was within the tool's tested envelope.
Boundary Capture created an inlet dataset. Boundary Data read it, and the child reached ready state.
The child remained at zero steps after the user narrowed the task to feasibility.
This is a small block-flow example with demonstration viscosity, not a pond or atmospheric calculation.

A second preflight changed the mapped case to use a bottom wall and a slip top.
Hawa Check Case rejected it with this message:

> Mapped inlet MVP requires periodic transverse faces; wall/open-edge intersections are not yet supported

This isolates the wall-boundary restriction using the valid demonstration scaling.
It does not establish that the actual pond geometry would otherwise pass.
The owned definition was saved idle, then closed. Pending cleanup was zero.
No Hawa code or installed plugin file was changed.

## Takeaways for Hawa work

1. Support mapped inflow together with ground/water walls and appropriate top/side boundaries.
2. Handle solid/fluid masks where child faces cut buildings.
3. Support the side/top inflow and reversing flow that urban wakes can produce.
4. Qualify the atmospheric model, including viscosity scaling, turbulence and wall treatment.

The new inlet transfer and quality reporting are useful progress.
Periodic transverse boundaries still prevent this release from representing our pond surface correctly.
The existing refinement and dense-grid limits remain. Separate uniform grids avoid requiring adaptive refinement for the first linked study.
The previous rejected city pilot must not be used as a boundary source.

`scope-result.json` records the conclusion. `ground-boundary-preflight.json` preserves the observed rejection.
`parent/`, `inlet.npz`, `mapped-case.json` and `case.gh` preserve the bounded transfer setup.
Use new recording and inlet paths before rerunning the saved definition.
