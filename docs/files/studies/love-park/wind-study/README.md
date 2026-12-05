# Pond wind study

Status: setup experiments complete. A useful pond wind result is still pending.

Latest: [November 9 feasibility report](feasibility-2026-11-09/README.md).
The new neutral solver supports rough ground and cropped buildings. Atmospheric parent-to-child transfer remains blocked.

A newer development build now supports bounded inlet transfer and result-quality reporting.
The [feasibility recheck](transfer-v1/README.md) confirms that ground-wall transfer remains blocked.
The first trial and revised-method descriptions below record the earlier build and proposal.

## What ran

Hawa 0.5 ran inside Rhino on PyTorch MPS.
The installed assembly hashes and source revisions are in `software.json`.
The latest fetched main revision is `d3a579366fd0b5778b1066d3e5d10210ad0d571a`.
Its solver and plugin sources match the local source checkout.

| Case | Grid | Steps | Simulated time | Disposition |
| --- | --- | --- | --- | --- |
| West, 12 m cells | 141 × 101 × 51 | 100 | 11.085 s | Setup trial only |
| West, 24 m cells | 71 × 51 × 26 | 1,500 | 332.55 s | Rejected as a pond wind result |

Both cases used a uniform 5 m/s inlet and Smagorinsky collision.
Density was 1.225 kg/m³. Lattice inlet Mach was 0.08.
The effective viscosity was 0.01 m²/s, about 667 times the selected molecular-air reference of 0.000015 m²/s.
This viscosity was a numerical experiment. It was not a calibrated atmospheric closure.
The bottom was a stationary wall. Side and top boundaries used slip conditions.
Ground was flat. Trees and atmospheric inflow turbulence were absent.

The 24 m case retained 58 building blocks within the 420 m selection radius.
It omitted 100 blocks without an above-ground lattice site.
The 12 m trial retained 95 blocks and omitted 63.
Each preparation file lists those choices. The source massing files remain unchanged.

The completed case had finite fields and positive density.
Its total fluid mass increased by about 1.4%. The open-domain flux was not independently balanced.
The maximum local lattice Mach reached about 0.46.
Only two fluid lattice sites lay over the pond at the 24 m sampling height.
These checks reject its use for sailing conclusions or child-case boundary conditions.
The figures show the rejected experiment. They are not a wind map for the boat.
No direction ranking, gust frequency or pond wind-speed prediction is established.

## Revised method

Use three linked air domains: city, neighbourhood, then the whole pond.
The city case supplies the neighbourhood boundaries.
The neighbourhood case supplies the pond boundaries.
Each child resolves geometry and flow at a smaller scale.
This is proposed one-way nesting. No linked run has completed.

`nested-plan.json` records starting bounds, cell counts, limits and required comparisons.
The west-wind proposal uses these uniform grids within each separate domain:

| Domain | Nominal cell size | Cell count | Purpose |
| --- | --- | --- | --- |
| City | 64 m | 710,790 | Broad urban flow and neighbourhood inflow |
| Neighbourhood | 4 m | 1,112,716 | Building wakes around the park |
| Whole pond | 0.5 m | 961,653 | Flow across the complete water footprint |

These are budget calculations. They are not approved final mesh choices.
Each fits Hawa's individual cell and estimated-memory limits.
That does not resolve the current boundary-import or viscosity limits.
A 0.25 m pond comparison needs a smaller domain, a larger budget or supported local refinement.

The proposed pond box is 90 × 80 × 16 m, centred on the pond origin.
It contains the full traced footprint, about 54 × 46 m, with surrounding air.
The shoreline trace has approximately 0.5–1 m interpretation uncertainty.
A finer numerical grid does not improve the source survey accuracy.
Nearby buildings cross some child faces. Their solid masks need consistent transfer.
The child boundaries must not prescribe fluid flow through those buildings.

`pond-probes.csv` defines 6,785 horizontal probe positions across the water footprint at 0.5 m spacing.
Each position has proposed sample heights of 0.5, 1, 2 and 4 m above the flat datum.
Those 27,140 points are sample locations. They contain no simulated wind values.
They do not establish the height of a future yacht's sail.

The city envelope starts with 5H upstream, lateral and top clearance, and 15H downstream clearance.
H is the tallest retained massing height, 443 m in the full source context.
The actual lattice bounds round outward. Larger-domain comparisons remain necessary.
The existing building data cover about 1.1 km radius. Outer terrain and missing urban context need review.
See the [AIJ guidelines](https://doi.org/10.1016/j.jweia.2008.02.058) and
[COST recommendations](https://bwk.kuleuven.be/bwf/projects/annex41/protected/data/Recommendations%20for%20CFD%20in%20wind%20engineering.pdf).
These references guide the proposed envelope. They do not validate this case.

## Boundary transfer

A child needs three velocity components across all open faces, with coordinates and physical time.
The transfer also needs source identity, masks, pressure reference, density and interpolation details.
Inflow and outflow treatment must follow the local flux direction.
The imposed boundary velocities must pass a flux-balance check.
Ground and water boundary assumptions need separate review.

A steady mean transfer can support a mean shelter study.
Wake fluctuations and gust studies need time-resolved transfer and sufficient parent sampling.
Interpolation cannot restore fluctuations absent from the parent.
The outer atmospheric profile, roughness and turbulence must be specified before interpreting results.
Water is a rigid surface for the air calculation. Water waves are outside this setup.

Hawa currently exports full velocity arrays through its public Checkpoint component.
Its inlet currently accepts only one speed along the domain X axis.
It has no public spatial or time-dependent boundary-field import.
Its single 2:1 refinement patch must remain inside the domain and clear of solid interfaces.
It cannot reach the bottom wall in this pond setup.
Custom closed obstacle meshes are supported. Custom graded volume meshes are not imported.

The FP32 relaxation check also rejects molecular air viscosity on the large parent cells.
Boundary import alone will not fix that numerical limitation.
The atmospheric model and its stability need a separate, tested solution.
No Hawa solver code or installed assembly was changed for this experiment.

## Files and repeatability

- `runs/`: each trial's closed geometry, settings, GH definition, status and available field export.
- `figures/`: diagnostic plots of the rejected pilot.
- `software.json`: pinned tool revisions and loaded assembly hashes.
- `nested-plan.json`: proposed domains and known blockers.
- `pond-probes.csv`: planned probe locations over the full footprint.
- `../../../scripts/love_park/wind/`: setup, nonblocking controls, analysis and plan preparation.

Run setup and controls through Rhino MCP in the intended session.
The scripts preserve existing GH documents and operate only on their recorded document ID.
Stop owned work before closing it. Do not overwrite the supplied examples.
The saved definitions open with Run false. Live solver state is not saved in a GH file.
The field export contains velocity, pressure, density and the solid mask.
The adjacent settings and status files supply its grid, time and coordinate frame.

Post-processing uses NumPy and Matplotlib from Hawa's environment.
It does not run a separate flow solver.
Field arrays, GH files and diagnostic PNG files use Git LFS.
External Hawa code retains GPL-3.0-only. It is not vendored here.
