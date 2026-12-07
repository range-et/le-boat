# 007 — Six-condition Toronto wind basis

Date: December 6, 2026  
Entry: 007

I pulled five years of hourly 10 m wind data for Love Park (2020–2024, 43,848 hours, Open-Meteo ERA5 reanalysis) to build a local wind rose.
PCA on the horizontal flow vectors `(u, v)` identified two main axes: `PC1` (56.7% variance, 19.3° WSW–ENE along the lakefront) and `PC2` (43.3% variance, 109.3° NNW–SSE cross-shore).
K-means clustering in `(u, v)` space selected six representative boundary conditions that span the local wind rose.

![Love Park 10 m wind rose, PCA axes and six boundary conditions](../studies/love-park/wind-study/climate-2020-2024/toronto-wind-rose-pca.png)

## Six nested Hawa CUDA simulations

Each boundary condition ran through a three-stage nested Hawa CFD chain in Rhino 8 Grasshopper on CUDA (`64 m` rotated city, `4 m` neighbourhood and `0.5 m` whole pond).
Conditions `bc1`–`bc5` ran at lattice Mach `0.03`, and `bc6-sw` ran at `0.02` to keep local Mach below Hawa's `0.10` transfer limit.
All six runs completed with `within-tested-envelope` numerical status and `transfer_eligible: true`.

| Condition | From (deg) | V10 (m/s) | Apr–Nov daytime | Pond z = 1 m med / max (m/s) | Retention S50 / Smax | A-Low p90 heel (deg) |
| --- | --- | --- | --- | --- | --- | --- |
| `bc1-nnw` | NNW (345.5) | 1.83 | 13.8% | 0.12 / 0.24 | 6.4% / 13.1% | 0.8 |
| `bc2-s` | S (174.9) | 2.15 | 29.1% | 0.36 / 0.61 | 16.6% / 28.4% | 5.3 |
| `bc3-w` | W (265.9) | 4.46 | 13.8% | 0.57 / 0.89 | 12.9% / 20.0% | 8.3 |
| `bc4-e` | E (80.4) | 4.19 | 17.1% | 0.24 / 0.27 | 5.7% / 6.4% | 0.8 |
| `bc5-nw` | NW (325.6) | 4.94 | 12.5% | 0.30 / 0.40 | 6.1% / 8.1% | 1.4 |
| `bc6-sw` | SW (214.0) | 5.48 | 13.7% | 0.74 / 0.90 | 13.5% / 16.4% | 6.7 |

![Six-condition pond wind basis at 1 m height](../studies/love-park/wind-study/runs/suite-6bc-2026-12-06/figures/pond-6bc-comparison.png)

## Directional shelter and refined governing limit

The six simulations separate Love Park into two clear directional shelter bands.
Blocked tower sectors (`E`, `NW`, `NNW`) retain only 5.7–6.4% of 10 m wind at 1 m height over the pond.
Open lakefront and corridor sectors (`S`, `SW`, `W`) retain 12.9–16.6% median and up to 28.4% peak (`bc2-s`).

![Directional wind retention and shallow-hull heel across the six conditions](../studies/love-park/wind-study/runs/suite-6bc-2026-12-06/figures/shelter-and-heel-6bc.png)

Across all six typical Toronto regimes, simulated pond median wind stays between `0.12` and `0.74 m/s`.
Even 90th-percentile regional wind days heel the `140 mm` beam, `650 g` bulb, `170 mm` draft hull with the Primary `A-Low` (`2,100 cm²`, `760 mm` mast) rig to only `0.8°–8.3°`.
The 8 in (`203.2 mm`) pond depth barrier still sets the hard upper stability ceiling (`V30 = 3.00 m/s` on `A-Low`, `3.93 m/s` on `B-Low`) during strong southerly storm gusts (`11–14 m/s` regional).
Everyday light-air shelter makes keeping full `A-Low` sail area and low wetted-surface drag essential for regular sailing.

## Limits and next work

Reanalysis wind inputs, CFD flow fields and hydrostatic calculations are experimental and unvalidated.
The simulations omit trees, terrain slope and water waves, and use short Stage C averaging windows.
Next steps are handheld anemometer checks at Love Park, the first 650 mm × 140 mm hull CAD layout in Rhino and underwater keel CFD.

AI use: Antigravity fetched the Open-Meteo ERA5 wind dataset, ran PCA and K-means clustering, executed all six nested Hawa CUDA runs in Rhino Grasshopper, compiled the expanded LaTeX PDF and wrote this entry.

Contains information licensed under the Open Government Licence – Toronto.  
© OpenStreetMap contributors, ODbL 1.0. Weather reanalysis data from Open-Meteo (ERA5).

[Compiled 6-condition LaTeX PDF report](../studies/love-park/wind-study/runs/suite-6bc-2026-12-06/report/love-park-6bc-wind-and-bounding-report.pdf) · [LaTeX source](../studies/love-park/wind-study/runs/suite-6bc-2026-12-06/report/love-park-6bc-wind-and-bounding-report.tex) · [Suite summary JSON](../studies/love-park/wind-study/runs/suite-6bc-2026-12-06/suite-summary.json) · [Wind rose summary JSON](../studies/love-park/wind-study/climate-2020-2024/wind-rose-summary.json)
