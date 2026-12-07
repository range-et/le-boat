# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Analyze all 6 nested Love Park boundary-condition simulations, compute shelter factors
and shallow-draft heel angles, and generate comparison figures."""
from pathlib import Path
from collections import Counter
import csv
import json
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[3]
STUDY = REPO / "studies/love-park/wind-study"
CLIMATE = STUDY / "climate-2020-2024"
SUITE = STUDY / "runs/suite-6bc-2026-12-06"
FIG_DIR = SUITE / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

RHO_A = 1.225
C_H = 1.10
# Shallow Wider Hull (140 mm beam, 170 mm draft, 650 g bulb, 1300 g total) from bounding_analysis.py
M_TOT = 1.30
GM_M = 0.0660
G = 9.81
Z_CLR = -0.085


def equilibrium_heel_deg(v_wind, area_m2, z_ce_m):
    """Solve m*g*GM*sin(theta) = 0.5*rho_a*V^2*A*C_H*(z_ce-z_clr)*cos^2(theta) for theta in [0, 85] deg."""
    if v_wind <= 0:
        return 0.0
    h_arm = z_ce_m - Z_CLR
    k = 0.5 * RHO_A * (v_wind ** 2) * area_m2 * C_H * h_arm
    rm_max = M_TOT * G * GM_M
    # k*(1 - s^2) = rm_max * s => k*s^2 + rm_max*s - k = 0, s = sin(theta)
    s = (-rm_max + math.sqrt(rm_max ** 2 + 4.0 * k * k)) / (2.0 * k) if k > 1e-12 else 0.0
    return math.degrees(math.asin(min(max(s, 0.0), 0.996)))


def load_pond_outline():
    verts, faces = [], []
    for line in (REPO / "studies/love-park/exports/pond_target.obj").read_text().splitlines():
        s = line.split()
        if not s:
            continue
        if s[0] == "v":
            verts.append([float(v) for v in s[1:4]])
        elif s[0] == "f":
            faces.append([int(v.split("/")[0]) - 1 for v in s[1:]])
    pv = np.array(verts)
    edges = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in faces for i in range(len(f)))
    adj = {}
    for (a, b), cnt in edges.items():
        if cnt == 1:
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
    s0 = next(iter(adj))
    loop, prev, cur = [s0], None, s0
    while True:
        nxt = next((n for n in adj[cur] if n != prev), None)
        if nxt is None or nxt == s0:
            break
        loop.append(nxt)
        prev, cur = cur, nxt
    return pv[loop, :2]


def trilinear_sample(vel, solid, origin, dx, pts):
    rel = (pts - origin) / dx
    n = np.array(vel.shape[1:])
    rel = np.clip(rel, 0.0, n - 1.000001)
    lo = np.floor(rel).astype(int)
    hi = np.minimum(lo + 1, n - 1)
    w = rel - lo
    out = np.zeros((len(pts), 3), dtype=np.float64)
    sup = np.zeros(len(pts), dtype=np.float64)
    for cx in (0, 1):
        ix = hi[:, 0] if cx else lo[:, 0]
        wx = w[:, 0] if cx else (1.0 - w[:, 0])
        for cy in (0, 1):
            iy = hi[:, 1] if cy else lo[:, 1]
            wy = w[:, 1] if cy else (1.0 - w[:, 1])
            for cz in (0, 1):
                iz = hi[:, 2] if cz else lo[:, 2]
                wz = w[:, 2] if cz else (1.0 - w[:, 2])
                wt = wx * wy * wz * (~solid[ix, iy, iz])
                sup += wt
                out += wt[:, None] * vel[:, ix, iy, iz].T
    valid = sup > 1e-8
    out[valid] /= sup[valid, None]
    out[~valid] = np.nan
    return out


def main():
    climate = json.loads((CLIMATE / "wind-rose-summary.json").read_text())
    bcs = climate["boundary_conditions"]
    pond_poly = load_pond_outline()
    pp = np.vstack([pond_poly, pond_poly[0]])

    with (STUDY / "pond-probes.csv").open() as f:
        rows = list(csv.DictReader(f))
    pts = np.array([[float(r["x_east_m"]), float(r["y_north_m"]), float(r["z_above_datum_m"])] for r in rows])
    m1 = pts[:, 2] == 1.0
    xs1 = np.unique(pts[m1, 0])
    ys1 = np.unique(pts[m1, 1])
    xi1 = np.searchsorted(xs1, pts[m1, 0])
    yi1 = np.searchsorted(ys1, pts[m1, 1])

    results = []
    grids_1m = {}
    vecs_1m = {}

    for bc in bcs:
        run_dir = SUITE / bc["id"]
        mf = json.loads((run_dir / "pond-recording/manifest.json").read_text())
        origin = np.array(mf["case"]["origin"], float)
        dx = float(mf["case"]["dx"])
        frames = mf["frames"]
        sel = frames[len(frames) // 2:]

        samples = []
        for entry in sel:
            with np.load(run_dir / "pond-recording" / entry["file"], allow_pickle=False) as d:
                samples.append(trilinear_sample(d["velocity"], d["solid"].astype(bool), origin, dx, pts))
        arr = np.asarray(samples)
        mean_u = np.nanmean(arr, axis=0)
        speed = np.linalg.norm(mean_u, axis=1)

        # Save per-condition CSV
        with (run_dir / "pond-probe-means.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["x_east_m", "y_north_m", "z_above_datum_m", "mean_ux_m_s", "mean_uy_m_s", "mean_uz_m_s", "mean_speed_m_s"])
            for p, mu, sp in zip(pts, mean_u, speed):
                w.writerow([f"{p[0]:.2f}", f"{p[1]:.2f}", f"{p[2]:.2f}", f"{mu[0]:.5f}", f"{mu[1]:.5f}", f"{mu[2]:.5f}", f"{sp:.5f}"])

        per_h = {}
        for z in (0.5, 1.0, 2.0, 4.0):
            mz = (pts[:, 2] == z) & np.isfinite(speed)
            spz = speed[mz]
            uxz, uyz = mean_u[mz, 0], mean_u[mz, 1]
            per_h[f"{z:g}m"] = {
                "p10": round(float(np.quantile(spz, 0.10)), 3),
                "median": round(float(np.median(spz)), 3),
                "p90": round(float(np.quantile(spz, 0.90)), 3),
                "max": round(float(spz.max()), 3),
                "mean_ux": round(float(uxz.mean()), 3),
                "mean_uy": round(float(uyz.mean()), 3),
                "shelter_median": round(float(np.median(spz) / bc["speed_10m_m_s"]), 4),
                "shelter_max": round(float(spz.max() / bc["speed_10m_m_s"]), 4),
            }

        # Grid at z = 1.0 m for comparison figure
        g1 = np.full((len(xs1), len(ys1)), np.nan)
        g1[xi1, yi1] = speed[m1]
        grids_1m[bc["id"]] = g1
        vecs_1m[bc["id"]] = mean_u[m1]

        # Heel angles at 1 m median, 1 m max, and scaled p90-day 1 m max
        v1_med = per_h["1m"]["median"]
        v1_max = per_h["1m"]["max"]
        v1_p90_day = v1_max * (bc["speed_p90_m_s"] / bc["speed_10m_m_s"])
        heel = {
            "a_low_med_deg": round(equilibrium_heel_deg(v1_med, 0.210, 0.355), 1),
            "a_low_max_deg": round(equilibrium_heel_deg(v1_max, 0.210, 0.355), 1),
            "a_low_p90_day_deg": round(equilibrium_heel_deg(v1_p90_day, 0.210, 0.355), 1),
            "b_low_p90_day_deg": round(equilibrium_heel_deg(v1_p90_day, 0.142, 0.295), 1),
            "v1_p90_day_m_s": round(v1_p90_day, 2),
        }

        q_rep = json.loads((run_dir / "quality-reports.json").read_text()) if (run_dir / "quality-reports.json").exists() else {}
        stage_c_q = q_rep.get("C / whole pond / numerical quality", {})
        results.append({
            **bc,
            "stage_c_window_s": [round(float(sel[0]["time"]), 2), round(float(sel[-1]["time"]), 2)],
            "stage_c_status": stage_c_q.get("status", "unknown"),
            "stage_c_peak_mach": round(float(stage_c_q.get("peak_sampled_lattice_mach", 0.0)), 4),
            "pond_heights": per_h,
            "shallow_wider_hull_heel": heel,
        })

    # --- Figure 1: 2x3 Grid of Pond Wind Fields at z = 1.0 m ---
    fig, axs = plt.subplots(2, 3, figsize=(15, 9.2), layout="constrained")
    vmax_all = max(r["pond_heights"]["1m"]["max"] for r in results)
    vmax_plot = max(1.0, round(vmax_all * 1.05, 1))
    pts1 = pts[m1]
    sub = np.where((np.isclose(pts1[:, 0] % 5.0, 0.0) | np.isclose(pts1[:, 0] % 5.0, 5.0)) &
                   (np.isclose(pts1[:, 1] % 5.0, 0.0) | np.isclose(pts1[:, 1] % 5.0, 5.0)))[0]
    for ax, r in zip(axs.flat, results):
        im = ax.pcolormesh(xs1, ys1, grids_1m[r["id"]].T, cmap="viridis", vmin=0.0, vmax=vmax_plot, shading="nearest")
        u1 = vecs_1m[r["id"]]
        ax.quiver(pts1[sub, 0], pts1[sub, 1], u1[sub, 0], u1[sub, 1], color="white", width=0.0042, alpha=0.9)
        ax.plot(pp[:, 0], pp[:, 1], color="#00c7cf", lw=1.6)
        h1 = r["pond_heights"]["1m"]
        ax.set(xlim=(-31, 28), ylim=(-26, 25), aspect="equal", xlabel="East (m)", ylabel="North (m)",
               title=(f"{r['id'].upper()}: FROM {r['compass_from']} ({r['met_from_deg']} deg), V10={r['speed_10m_m_s']} m/s\n"
                      f"z=1 m: med {h1['median']:.2f} m/s (S={100*h1['shelter_median']:.1f}%), max {h1['max']:.2f} m/s"))
        ax.grid(alpha=0.14)
    fig.colorbar(im, ax=axs.ravel().tolist(), label="Mean horizontal wind speed at z = 1.0 m (m/s)", shrink=0.72)
    fig.suptitle(
        "Love Park 6-Condition Wind Basis at Sail Height (z = 1.0 m, 0.5 m Pond Grid, Hawa CUDA)\n"
        "Experimental unvalidated neutral-external solver; directions and speeds from 2020-2024 ERA5 K-means clusters.",
        fontsize=12,
    )
    fig1_path = FIG_DIR / "pond-6bc-comparison.png"
    fig.savefig(fig1_path, dpi=165)
    plt.close(fig)

    # --- Figure 2: Shelter Factor & Heel Angle Across the 6 Conditions ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), layout="constrained")
    labels = [f"{r['id'].upper()}\n({r['speed_10m_m_s']} m/s)" for r in results]
    x = np.arange(len(results))
    s_med = [100 * r["pond_heights"]["1m"]["shelter_median"] for r in results]
    s_max = [100 * r["pond_heights"]["1m"]["shelter_max"] for r in results]
    w = 0.36
    ax1.bar(x - w / 2, s_med, w, label="Pond median / V10 (%)", color="#1f77b4")
    ax1.bar(x + w / 2, s_max, w, label="Pond max / V10 (%)", color="#17becf")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.5)
    ax1.set(ylabel="Wind retention at z = 1.0 m (% of V10)", title="A. Directional Wind Shelter at Love Park (z = 1.0 m)")
    ax1.grid(axis="y", alpha=0.2)
    ax1.legend(fontsize=8.5)

    h_a_med = [r["shallow_wider_hull_heel"]["a_low_max_deg"] for r in results]
    h_a_p90 = [r["shallow_wider_hull_heel"]["a_low_p90_day_deg"] for r in results]
    h_b_p90 = [r["shallow_wider_hull_heel"]["b_low_p90_day_deg"] for r in results]
    w2 = 0.26
    ax2.bar(x - w2, h_a_med, w2, label="A-Low (2100 cm²), typical max", color="#2ca02c")
    ax2.bar(x, h_a_p90, w2, label="A-Low (2100 cm²), p90 day max", color="#ff7f0e")
    ax2.bar(x + w2, h_b_p90, w2, label="B-Low (1420 cm²), p90 day max", color="#9467bd")
    ax2.axhline(30.0, color="#d62728", lw=1.6, ls="--", label="30 deg heel design limit")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.5)
    ax2.set(ylabel="Equilibrium heel angle (deg)", title="B. Calculated Heel on 140 mm / 650 g Shallow Hull (170 mm draft)")
    ax2.grid(axis="y", alpha=0.2)
    ax2.legend(fontsize=8.0)

    fig2_path = FIG_DIR / "shelter-and-heel-6bc.png"
    fig.savefig(fig2_path, dpi=165)
    plt.close(fig)

    out = {
        "suite_name": SUITE.name,
        "status": "experimental-6bc-suite-complete",
        "conditions": results,
        "figures": {"comparison": str(fig1_path), "shelter_and_heel": str(fig2_path)},
    }
    (SUITE / "suite-summary.json").write_text(json.dumps(out, indent=2) + "\n")
    for r in results:
        h1 = r["pond_heights"]["1m"]
        hl = r["shallow_wider_hull_heel"]
        print(f"{r['id']:8s} | FROM {r['compass_from']:3s} ({r['speed_10m_m_s']:4.2f} m/s) | z=1m med={h1['median']:.2f} max={h1['max']:.2f} (S={100*h1['shelter_median']:4.1f}%) | p90_1m={hl['v1_p90_day_m_s']:.2f} m/s | A-Low p90 heel={hl['a_low_p90_day_deg']:4.1f} deg")


if __name__ == "__main__":
    main()
