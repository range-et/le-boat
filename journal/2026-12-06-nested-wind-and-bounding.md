# 006 — Nested wind study and shallow-draft bounding

Date: December 6, 2026  
Entry: 006

I updated Hawa to `main` (`a108b00`), built the Rhino 8 Grasshopper plugin and ran the three-stage Love Park west-wind simulation on CUDA.
The run linked a 64 m city domain, a 4 m neighbourhood domain and a 0.5 m whole-pond domain using `BoundarySeries v2`.
All three stages completed inside Hawa's low-Mach numerical envelope (`within-tested-envelope`, `transfer_eligible: true`, zero Mach-exceedance cells).

## Simulation setup and local adjustments

The case used a uniform 5.0 m/s west reference wind (`z_ref = 10 m`), molecular air viscosity (`1.5e-5 m²/s`) and lattice Mach `0.03`.
Lowering lattice Mach from `0.05` to `0.03` kept startup Mach below Hawa's `0.10` transfer limit.
Stage C applied water roughness `z0 = 0.0002 m` over the traced pond footprint and `0.01 m` elsewhere.

Two local runtime adjustments were used on this Windows machine.
Rhino's `hawa-py39` environment used `torch 2.8.0+cu128` on an RTX 5070 Ti GPU.
The installed Grasshopper `admission.py` default `memory_limit_mb` was raised from `1024` to `4096 MiB`.
Stage B's north edge was trimmed from `Y = 240 m` to `188 m`, and Stage C's east edge was trimmed from `X = 45 m` to `31.5 m`.
Both trims cleared single parent solid blocks while keeping all 27,140 pond probes inside Stage C.

| Stage | Cell (m) | Grid | Buildings | Steps / Frames | Time (s) | Peak Ma |
| --- | --- | --- | --- | --- | --- | --- |
| A / City | 64.0 | 174 × 95 × 43 | 115 | 1,600 / 33 | 0–354.7 | 0.0614 |
| B / Neighbourhood | 4.0 | 121 × 108 × 76 | 90 | 4,200 / 29 | 0–58.2 | 0.0665 |
| C / Whole Pond | 0.5 | 154 × 161 × 33 | 1 | 4,500 / 31 | 0–7.79 | 0.0099 |

![Three-stage nested west-wind overview](../studies/love-park/wind-study/runs/west-nested-2026-12-05-v2/figures/stages-overview.png)

## Simulated pond wind results

Stage C frames 15–30 (`t = 3.90–7.79 s`) were sampled at all 6,785 horizontal locations in `pond-probes.csv` across four heights.
Downtown towers to the west and northwest shelter the pond heavily.
Wind speed rises toward the south and southeast lobe of the pond with a slight south-southeast deflection.

| Height (m) | p10 / Median / p90 (m/s) | Max (m/s) | Median / 5 m/s | Mean Ux (m/s) | Mean Uy (m/s) |
| --- | --- | --- | --- | --- | --- |
| 0.5 | 0.31 / 0.39 / 0.54 | 0.61 | 7.8% | +0.39 | −0.07 |
| 1.0 | 0.37 / 0.47 / 0.64 | 0.73 | 9.4% | +0.47 | −0.09 |
| 2.0 | 0.43 / 0.54 / 0.72 | 0.82 | 10.7% | +0.54 | −0.11 |
| 4.0 | 0.48 / 0.58 / 0.76 | 0.87 | 11.6% | +0.57 | −0.17 |

![Pond wind speed and vectors at 0.5, 1, 2 and 4 m](../studies/love-park/wind-study/runs/west-nested-2026-12-05-v2/figures/pond-wind-heights.png)

## Shallow-draft bounding calculations

Using the DragonForce 65 (DF65) as a base reference, I calculated first-order hydrostatic stability and sail heeling limits under the 8 in (`203.2 mm`) minimum pond depth.
Allowing `33.2 mm` bottom clearance sets a maximum static draft of `170 mm`, a 48.5% reduction from a nominal `330 mm` DF65 draft.

**Governing limit:** shallow-draft righting moment under the 8 in depth barrier.
On a narrow `116.5 mm` DF65 hull with a `550 g` bulb, cutting draft to `170 mm` lowers metacentric height `GM` by 65.5% (from `112.0 mm` to `38.6 mm`).
Righting moment at 30° heel drops from `0.659 N·m` to `0.227 N·m`.
A stock tall DF65 A-rig (`2,226 cm²`, `915 mm` mast) reaches 30° heel at `1.96 m/s`, leaving little margin for gusts or unsheltered south lakefront wind.

Widening the hull beam to about `140 mm` (still fitting the 180 mm Bambu A1 mini plate) with a `650 g` bulb (`1,300 g` total mass) raises `GM` to `66.0 mm` and 30° righting moment to `0.421 N·m`.
Lowering mast height by about 17–20% while keeping the DF65 two-sail split (65.5% mainsail, 34.5% jib) preserves light-air area and restores gust margin.

| Rig | Total area (cm²) | Mainsail (cm²) | Jib (cm²) | Mast above deck (mm) | V30 on 140 mm / 650 g hull (m/s) |
| --- | --- | --- | --- | --- | --- |
| DF65 Stock A-Rig (ref.) | 2,226 | 1,460 | 766 | 915 | 2.67 (3.11 at 330 mm draft) |
| Primary A-Low (sheltered) | 2,100 | 1,375 | 725 | 760 | 3.00 |
| Gust B-Low (high / south) | 1,420 | 930 | 490 | 615 | 3.93 |

![Righting moment and sail-sizing bounding tradeoffs](../studies/love-park/wind-study/runs/west-nested-2026-12-05-v2/report/bounding-tradeoffs.png)

## Limits and next work

These CFD outputs and hydrostatic numbers are experimental and unvalidated.
The simulation models west wind only on flat ground with rigid water and no trees.
Stage C's `3.90 s` averaging window is too short for converged turbulence statistics.
Planned work includes physical anemometer checks at Love Park (especially during south winds), multi-direction CFD runs, underwater keel CFD for leeway control and the first hull CAD model.

AI use: Antigravity updated and installed Hawa on CUDA, ran the Rhino Grasshopper simulation, wrote the bounding calculations, compiled the LaTeX report and prepared this entry.

Contains information licensed under the Open Government Licence – Toronto.  
© OpenStreetMap contributors, ODbL 1.0.

[Compiled LaTeX PDF report](../studies/love-park/wind-study/runs/west-nested-2026-12-05-v2/report/love-park-wind-and-bounding-study.pdf) · [LaTeX source](../studies/love-park/wind-study/runs/west-nested-2026-12-05-v2/report/love-park-wind-and-bounding-study.tex) · [Run summary JSON](../studies/love-park/wind-study/runs/west-nested-2026-12-05-v2/summary.json) · [Bounding numbers JSON](../studies/love-park/wind-study/runs/west-nested-2026-12-05-v2/report/bounding-numbers.json)
