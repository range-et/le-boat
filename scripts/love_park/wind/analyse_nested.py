# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Sample Stage C (0.5 m) pond recording at pond-probes.csv and save CSV, JSON summary, and figure."""
from pathlib import Path
import csv
import hashlib
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

REPO = Path(__file__).resolve().parents[3]
STUDY = REPO / "studies/love-park/wind-study"
RUN = STUDY / "runs/west-nested-2026-12-05-v2"


def load_obj_outline(path):
    verts, faces = [], []
    for line in path.read_text().splitlines():
        s = line.split()
        if not s:
            continue
        if s[0] == "v":
            verts.append([float(v) for v in s[1:4]])
        elif s[0] == "f":
            faces.append([int(v.split("/")[0]) - 1 for v in s[1:]])
    return np.array(verts), faces


def trilinear_sample(vel, solid, origin, dx, pts):
    """Trilinear sample velocity (3, nx, ny, nz) at world points (N, 3) with fluid-normalized weights."""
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
    mf = json.loads((RUN / "pond-recording/manifest.json").read_text())
    origin = np.array(mf["case"]["origin"], dtype=np.float64)
    dx = float(mf["case"]["dx"])
    frames = mf["frames"]
    # Average over the latter half of the Stage C recording (frames 15..30)
    sel = frames[len(frames) // 2 :]

    with (STUDY / "pond-probes.csv").open() as f:
        rows = list(csv.DictReader(f))
    pts = np.array([[float(r["x_east_m"]), float(r["y_north_m"]), float(r["z_above_datum_m"])] for r in rows])

    samples = []
    for entry in sel:
        with np.load(RUN / "pond-recording" / entry["file"], allow_pickle=False) as d:
            u = d["velocity"]
            solid = d["solid"].astype(bool)
        samples.append(trilinear_sample(u, solid, origin, dx, pts))
    arr = np.asarray(samples)  # (T, N, 3)
    mean_u = np.nanmean(arr, axis=0)
    rms_u = np.sqrt(np.nanmean((arr - mean_u[None, :, :]) ** 2, axis=0))
    speed = np.linalg.norm(mean_u, axis=1)
    rms_speed = np.linalg.norm(rms_u, axis=1)

    csv_out = RUN / "pond-probe-means.csv"
    with csv_out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["x_east_m", "y_north_m", "z_above_datum_m", "mean_ux_m_s", "mean_uy_m_s", "mean_uz_m_s", "mean_speed_m_s", "rms_speed_m_s", "speed_ratio_to_5ms"])
        for p, mu, sp, rs in zip(pts, mean_u, speed, rms_speed):
            w.writerow([f"{p[0]:.2f}", f"{p[1]:.2f}", f"{p[2]:.2f}", f"{mu[0]:.5f}", f"{mu[1]:.5f}", f"{mu[2]:.5f}", f"{sp:.5f}", f"{rs:.5f}", f"{sp/5.0:.5f}"])

    heights = sorted(set(pts[:, 2].tolist()))
    per_height = {}
    for z in heights:
        m = (pts[:, 2] == z) & np.isfinite(speed)
        sp_z = speed[m]
        ux_z = mean_u[m, 0]
        uy_z = mean_u[m, 1]
        per_height[f"{z:g}m"] = {
            "valid_probes": int(m.sum()),
            "speed_m_s_quantiles_p10_p50_p90": [round(float(x), 4) for x in np.quantile(sp_z, [0.1, 0.5, 0.9])],
            "speed_m_s_mean": round(float(sp_z.mean()), 4),
            "speed_m_s_max": round(float(sp_z.max()), 4),
            "speed_ratio_to_5ms_median": round(float(np.median(sp_z) / 5.0), 4),
            "mean_ux_m_s": round(float(ux_z.mean()), 4),
            "mean_uy_m_s": round(float(uy_z.mean()), 4),
            "reverse_x_flow_fraction": round(float((ux_z < 0).mean()), 4),
        }

    # Plot 4-panel pond wind map at 0.5, 1, 2, 4 m
    pv, pf = load_obj_outline(REPO / "studies/love-park/exports/pond_target.obj")
    from collections import Counter
    edges = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in pf for i in range(len(f)))
    adj = {}
    for (a, b), cnt in edges.items():
        if cnt == 1:
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
    s0 = next(iter(adj))
    loop = [s0]
    prev, cur = None, s0
    while True:
        nxt = next((n for n in adj[cur] if n != prev), None)
        if nxt is None or nxt == s0:
            break
        loop.append(nxt)
        prev, cur = cur, nxt
    pond_poly = pv[loop, :2]

    fig, axs = plt.subplots(2, 2, figsize=(12, 10), layout="constrained")
    vmax = max(0.9, float(np.nanpercentile(speed, 99)))
    for ax, z in zip(axs.flat, heights):
        m = pts[:, 2] == z
        xs = np.unique(pts[m, 0])
        ys = np.unique(pts[m, 1])
        grid = np.full((len(xs), len(ys)), np.nan)
        xi = np.searchsorted(xs, pts[m, 0])
        yi = np.searchsorted(ys, pts[m, 1])
        grid[xi, yi] = speed[m]
        im = ax.pcolormesh(xs, ys, grid.T, cmap="viridis", vmin=0.0, vmax=vmax, shading="nearest")
        sub = np.where(m)[0][::70]
        ax.quiver(pts[sub, 0], pts[sub, 1], mean_u[sub, 0], mean_u[sub, 1], color="white", scale=12, width=0.0035, alpha=0.9)
        pp = np.vstack([pond_poly, pond_poly[0]])
        ax.plot(pp[:, 0], pp[:, 1], color="#00c7cf", lw=1.6)
        ax.set(xlim=(-31, 28), ylim=(-26, 25), aspect="equal", xlabel="East (m)", ylabel="North (m)", title=f"z = {z:g} m (median {per_height[f'{z:g}m']['speed_m_s_quantiles_p10_p50_p90'][1]:.2f} m/s)")
        ax.grid(alpha=0.15)
    fig.colorbar(im, ax=axs.ravel().tolist(), label="Mean horizontal speed (m/s)", shrink=0.75)
    fig.suptitle(
        "Love Park 3-stage nested west-wind simulation (64 m -> 4 m -> 0.5 m, Ma=0.03, CUDA)\n"
        "Experimental unvalidated neutral-external solver; averaged over Stage C t = 3.90-7.79 s (16 frames).",
        fontsize=11,
    )
    fig_dir = RUN / "figures"
    fig_dir.mkdir(exist_ok=True)
    fig_path = fig_dir / "pond-wind-heights.png"
    fig.savefig(fig_path, dpi=160)
    plt.close(fig)

    # Also plot 3-stage overview (final frame of city, neighbourhood, whole pond)
    bv, bf = load_obj_outline(REPO / "studies/love-park/exports/wind_buildings.obj")
    roofs = [bv[f, :2] for f in bf if min(bv[f, 2]) > 0 and np.ptp(bv[f, 2]) < 0.001]
    fig2, axs2 = plt.subplots(1, 3, figsize=(16, 5.2), layout="constrained")
    specs = [
        ("city-recording", "Stage A: City (64 m)", 0, (-1200, 1200), (-800, 1200), 6.0, 2),
        ("neighbourhood-recording", "Stage B: Neighbourhood (4 m)", 1, (-240, 240), (-240, 188), 3.5, 6),
        ("pond-recording", "Stage C: Whole Pond (0.5 m)", 2, (-45, 31.5), (-40, 40), 0.9, 10),
    ]
    for ax, (rec, title, k, xlim, ylim, vmax_s, step) in zip(axs2, specs):
        mf_s = json.loads((RUN / rec / "manifest.json").read_text())
        orig_s = np.array(mf_s["case"]["origin"], float)
        dx_s = float(mf_s["case"]["dx"])
        last = mf_s["frames"][-1]
        t_last = float(last["time"])
        with np.load(RUN / rec / last["file"], allow_pickle=False) as d:
            u_s = d["velocity"]
            sol_s = d["solid"].astype(bool)
        z_m = orig_s[2] + k * dx_s
        nx_s, ny_s = u_s.shape[1], u_s.shape[2]
        x_s = orig_s[0] + np.arange(nx_s) * dx_s
        y_s = orig_s[1] + np.arange(ny_s) * dx_s
        Xs, Ys = np.meshgrid(x_s, y_s, indexing="ij")
        sp_s = np.where(~sol_s[:, :, k], np.linalg.norm(u_s[:, :, :, k], axis=0), np.nan)
        im_s = ax.pcolormesh(Xs, Ys, sp_s, cmap="viridis", vmin=0, vmax=vmax_s, shading="nearest")
        ux_s = np.where(~sol_s[:, :, k], u_s[0, :, :, k], np.nan)
        uy_s = np.where(~sol_s[:, :, k], u_s[1, :, :, k], np.nan)
        ax.quiver(Xs[::step, ::step], Ys[::step, ::step], ux_s[::step, ::step], uy_s[::step, ::step], color="white", alpha=0.85, width=0.003)
        ax.add_collection(PolyCollection(roofs, facecolor="#2c333a", edgecolor="none", alpha=0.78, zorder=3))
        pp = np.vstack([pond_poly, pond_poly[0]])
        ax.plot(pp[:, 0], pp[:, 1], color="#00c7cf", lw=1.6, zorder=5)
        ax.set(xlim=xlim, ylim=ylim, aspect="equal", xlabel="East (m)", ylabel="North (m)", title=f"{title}\nz = {z_m:g} m, t = {t_last:.1f} s")
        ax.grid(alpha=0.12)
        fig2.colorbar(im_s, ax=ax, label="Speed (m/s)", shrink=0.8)
    fig2.suptitle(
        "Love Park 3-stage nested west-wind simulation (final frames, Ma=0.03, CUDA)\n"
        "Experimental unvalidated neutral-external solver; pond outlined in cyan, buildings in dark grey.",
        fontsize=12,
    )
    overview_path = fig_dir / "stages-overview.png"
    fig2.savefig(overview_path, dpi=160)
    plt.close(fig2)

    summary = {
        "run_name": RUN.name,
        "status": "experimental-simulation-complete",
        "scope_note": "Experimental unvalidated neutral-external LBM simulation in Rhino/Hawa on CUDA. Not physically validated; short Stage C averaging window (3.90 s) is insufficient for converged turbulence statistics.",
        "hawa_commit": "a108b00",
        "local_runtime_overrides": [
            "Rhino hawa-py39 upgraded from torch==2.8.0+cpu to torch==2.8.0+cu128 (NVIDIA GeForce RTX 5070 Ti)",
            "Installed Grasshopper admission.py default memory_limit_mb raised from 1024 to 4096 MiB"
        ],
        "domain_adjustments": [
            "Stage B north boundary trimmed from Y=240 m to Y=188 m to avoid one 64 m 2x2x2 solid parent block",
            "Stage C east boundary trimmed from X=45 m to X=31.5 m to avoid a 4 m solid parent block while keeping the entire pond footprint inside"
        ],
        "stage_c_averaging_window_s": [round(float(sel[0]["time"]), 4), round(float(sel[-1]["time"]), 4)],
        "stage_c_frames_averaged": len(sel),
        "pond_probes_by_height": per_height,
        "outputs": {
            "case_gh": str(RUN / "case.gh"),
            "pond_probe_means_csv": str(csv_out),
            "figure_png": str(fig_path),
            "quality_reports_json": str(RUN / "quality-reports.json"),
        },
    }
    (RUN / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(per_height, indent=2))


if __name__ == "__main__":
    main()
