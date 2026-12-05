# Hawa feasibility recheck — November 9, 2026

**Decision: a standalone experimental urban-airflow case is now plausible. The linked city → neighbourhood → whole-pond study remains blocked.**

This report supersedes the earlier blanket ground-wall and molecular-air capability statements.
It assesses the current local development source and installed Python files, rather than a new public release.
The source checkout contains uncommitted development changes. `checks.json` records exact hashes and fresh preflight results.

## What changed

| Requirement | Current capability | Consequence for Le Boat |
| --- | --- | --- |
| Molecular air on coarse cells | Experimental shifted-population neutral solver preserves small relaxation increments. | Earlier legacy FP32 rejection is no longer a universal blocker. The new mode needs its own qualified operating range. |
| Ground and open boundaries | Neutral external mode combines a rough floor with supported side/top velocity or open faces. | A standalone building-flow experiment can include ground. |
| Buildings crossing faces | Closed source geometry supplies a solid halo and boundary ownership. | Supported cropped-building cases are now possible. General separated-flow accuracy remains unqualified. |
| Mapped inflow with walls | General NEE boundaries support compatible v1 mapped X− inflow and wall edges. | The previous periodic-only restriction is no longer universal. Compatibility constraints still apply. |
| Atmospheric parent → child transfer | Neutral mode rejects imported boundary fields. Its results are explicitly ineligible for normal transfer. | This directly blocks our proposed three-stage calculation. |
| Multi-face time-dependent flow | World-space BoundarySeries v2 and atmospheric nesting remain open. | Building wakes entering through several child faces cannot yet be transferred as proposed. |
| Fine pond grid with coarse surroundings | No new wall-contact multilevel refinement or custom graded volume-mesh import. | A single city-sized domain cannot economically provide the desired pond resolution through these features. |

The existing v1 transfer path and new neutral solver cannot be treated as one supported combination.
Open-face reversal handling does not imply support for imported time-dependent flow on all faces.

## Fresh checks performed

The current Hawa `check_case` accepted its cropped-building neutral external fixture at molecular air viscosity.
The fixture includes rough ground and open boundaries. It is a small feature preflight, not the Love Park geometry.
Adding an imported boundary-field reference to the same case was rejected:

> Neutral precursor does not support boundary_field

The validator rejects the combination before reading a dataset.
The quality implementation also forces `transfer_eligible` false for neutral cases, regardless of a numerical-health pass.
The installed `neutral.py`, `neutral_external.py`, `quality.py` and `plugin.py` match the inspected source hashes.
No new flow simulation, Rhino run, atmospheric benchmark or full compatibility suite was run for this feasibility report.

## Existing upstream evidence reviewed

The current neutral-coupling record reports analytic wall checks, a convected-pulse comparison, cropped-building CPU/MPS comparisons and a stationary-channel test.
It also reports example 30 completing 1,000 embedded MPS steps with valid field output.
Those are upstream results, not fresh passes from this review.
The record explicitly leaves physical atmospheric validation and multi-face atmospheric nesting unverified.
Its recorded `plugin.py` hash differs from the current file after subsequent development.
The current neutral operator hashes match that record. Historical evidence is therefore scoped to its recorded build.

Sources in the external Hawa checkout:

- `docs/general-boundaries.md`
- `docs/neutral-coupling-review.md`
- `docs/verification-neutral-coupling.json`
- `docs/atmosphere-delivery.md`
- `docs/compatibility-matrix.md`
- `src/hawa/neutral.py`, `src/hawa/quality.py`

## Next work that would unlock the proposed study

1. Implement compatible boundary-series capture/import for the shifted neutral solver.
2. Support world-space multi-face time histories, fluid/solid masks and incoming/outgoing flow at child boundaries.
3. Verify that coupled path against a larger single-domain reference, including flux, physical time, spin-up and statistics.
4. Qualify neutral turbulence, wall sampling and land/water roughness transitions for building wakes near the pond.

A future standalone city experiment could explore broad flow patterns with the new neutral mode.
It would still need a sensible domain, resolution checks and sufficient settling/averaging.
It would not establish wind across the whole pond at sail height.
The proposed 0.5 m pond box still fits the earlier standalone cell-count budget, but cannot yet receive its required parent flow.
Neutral-grid sample heights also use cell-centred wall offsets, so the earlier probe/grid plan needs remapping before use.

Relevant upstream open items are HAWA-003, HAWA-004 and HAWA-011.
HAWA-009 covers optional multilevel refinement. Refinement is not a prerequisite if the separate uniform-grid coupling is completed.
