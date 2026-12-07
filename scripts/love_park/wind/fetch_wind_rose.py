# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Fetch 5-year hourly 10 m wind data for Love Park, Toronto, build a wind rose,
run PCA on (u, v) wind vectors, and select 6 representative CFD boundary conditions."""
from pathlib import Path
import json
import math
import urllib.request
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[3]
STUDY = REPO / "studies/love-park/wind-study"
CLIMATE = STUDY / "climate-2020-2024"
CLIMATE.mkdir(parents=True, exist_ok=True)

LAT = 43.64073
LON = -79.37982
START_DATE = "2020-01-01"
END_DATE = "2024-12-31"
RAW_PATH = CLIMATE / "open-meteo-hourly-2020-2024.json"


def fetch_wind_data():
    if RAW_PATH.exists():
        return json.loads(RAW_PATH.read_text())
    url = (
        f"https://archive-api.open-meteo.com/v1/archive"
        f"?latitude={LAT}&longitude={LON}"
        f"&start_date={START_DATE}&end_date={END_DATE}"
        f"&hourly=wind_speed_10m,wind_direction_10m,wind_gusts_10m"
        f"&wind_speed_unit=ms&timezone=America%2FToronto"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "le-boat-wind-study/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    RAW_PATH.write_text(json.dumps(data))
    return data


def met_to_uv(speed, dir_from_deg):
    """Convert meteorological wind (direction FROM, deg CW from N) to Cartesian flow vector (u east, v north)."""
    rad = np.deg2rad(dir_from_deg)
    u = -speed * np.sin(rad)
    v = -speed * np.cos(rad)
    return u, v


def uv_to_met(u, v):
    speed = float(np.hypot(u, v))
    # Flow heading angle (CCW from East, for Hawa domain X axis)
    flow_deg = float(np.rad2deg(np.arctan2(v, u)) % 360.0)
    # Meteorological FROM direction (CW from North)
    from_deg = float((np.rad2deg(np.arctan2(-u, -v))) % 360.0)
    return speed, from_deg, flow_deg


def compass16(deg):
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    return dirs[int(((deg + 11.25) % 360.0) // 22.5)]


def kmeans_2d(X, k=6, seed=42, iters=100):
    rng = np.random.default_rng(seed)
    # Deterministic angular initialization around the rose + k-means refinement
    angles = np.linspace(0, 2 * np.pi, k, endpoint=False) + 0.15
    r = np.median(np.linalg.norm(X, axis=1))
    centers = np.c_[r * np.cos(angles), r * np.sin(angles)]
    for _ in range(iters):
        d2 = ((X[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        labels = d2.argmin(axis=1)
        new_centers = np.array([
            X[labels == j].mean(axis=0) if np.any(labels == j) else centers[j]
            for j in range(k)
        ])
        if np.allclose(new_centers, centers, atol=1e-6):
            break
        centers = new_centers
    return centers, labels


def main():
    raw = fetch_wind_data()
    hourly = raw["hourly"]
    times = hourly["time"]
    spd = np.array(hourly["wind_speed_10m"], dtype=float)
    wdir = np.array(hourly["wind_direction_10m"], dtype=float)
    gust = np.array(hourly["wind_gusts_10m"], dtype=float)

    valid = np.isfinite(spd) & np.isfinite(wdir)
    spd, wdir, gust = spd[valid], wdir[valid], gust[valid]
    months = np.array([int(t[5:7]) for t, ok in zip(times, valid) if ok])
    hours = np.array([int(t[11:13]) for t, ok in zip(times, valid) if ok])
    sailing = (months >= 4) & (months <= 11) & (hours >= 8) & (hours <= 20)

    u, v = met_to_uv(spd, wdir)
    X = np.c_[u, v]

    # PCA on centered 2D (u, v) wind vectors
    mean_uv = X.mean(axis=0)
    Xc = X - mean_uv
    cov = np.cov(Xc.T)
    eigvals, eigvecs = np.linalg.eigh(cov)
    order = np.argsort(eigvals)[::-1]
    eigvals = eigvals[order]
    eigvecs = eigvecs[:, order]
    var_ratio = eigvals / eigvals.sum()

    # K-means clustering on (u, v) to obtain 6 major directional/speed boundary conditions
    centers, labels = kmeans_2d(X, k=6, seed=42)
    conditions = []
    for j in range(6):
        m = labels == j
        cu, cv = centers[j]
        c_spd, c_from, c_flow = uv_to_met(cu, cv)
        c_spd_p90 = float(np.quantile(spd[m], 0.90))
        c_gust_p50 = float(np.median(gust[m]))
        conditions.append({
            "id": f"bc{j+1}",
            "compass_from": compass16(c_from),
            "met_from_deg": round(c_from, 1),
            "flow_angle_deg": round(c_flow, 1),
            "u_east_m_s": round(float(cu), 3),
            "v_north_m_s": round(float(cv), 3),
            "speed_10m_m_s": round(c_spd, 2),
            "speed_p90_m_s": round(c_spd_p90, 2),
            "gust_median_m_s": round(c_gust_p50, 2),
            "share_all_hours_pct": round(100.0 * float(m.mean()), 2),
            "share_sailing_hours_pct": round(100.0 * float((m & sailing).sum() / sailing.sum()), 2),
            "hours_count": int(m.sum()),
        })
    # Sort by share of all hours descending and relabel bc1..bc6
    conditions.sort(key=lambda c: c["share_all_hours_pct"], reverse=True)
    for idx, c in enumerate(conditions):
        c["id"] = f"bc{idx+1}-{c['compass_from'].lower()}"

    # --- Plot: Wind Rose + PCA / 6-Condition Vector Space ---
    fig = plt.figure(figsize=(14, 6.2), layout="constrained")
    ax1 = fig.add_subplot(1, 2, 1, projection="polar")
    ax1.set_theta_zero_location("N")
    ax1.set_theta_direction(-1)

    n_bins = 16
    edges = np.linspace(0, 360, n_bins + 1)
    width = 2 * np.pi / n_bins * 0.88
    speed_bins = [(0, 2, "#d1e5f0", "0-2 m/s"),
                  (2, 4, "#92c5de", "2-4 m/s"),
                  (4, 6, "#4393c3", "4-6 m/s"),
                  (6, 9, "#2166ac", "6-9 m/s"),
                  (9, 50, "#053061", ">9 m/s")]
    shifted = (wdir + 11.25) % 360.0
    bottom = np.zeros(n_bins)
    thetas = np.deg2rad(np.arange(0, 360, 22.5))
    for lo, hi, col, lbl in speed_bins:
        cnt = np.zeros(n_bins)
        for i in range(n_bins):
            m = (shifted >= edges[i]) & (shifted < edges[i + 1]) & (spd >= lo) & (spd < hi)
            cnt[i] = 100.0 * m.sum() / len(spd)
        ax1.bar(thetas, cnt, width=width, bottom=bottom, color=col, edgecolor="white", lw=0.4, label=lbl)
        bottom += cnt
    ax1.set_title("A. Love Park 10 m Wind Rose (2020-2024, Open-Meteo ERA5)\nDirection wind blows FROM (43,848 hourly samples)", pad=14, fontsize=10.5)
    ax1.legend(title="10 m speed", loc="lower left", bbox_to_anchor=(-0.15, -0.05), fontsize=8.5)

    # Panel B: (u, v) vector scatter + PCA axes + 6 cluster centroids
    ax2 = fig.add_subplot(1, 2, 2)
    sub = np.arange(0, len(X), 4)
    ax2.scatter(X[sub, 0], X[sub, 1], s=2, alpha=0.14, color="#6c7a89", rasterized=True)
    # PCA axes scaled by 2*sigma
    for k_pc, (val, vec, col) in enumerate([(eigvals[0], eigvecs[:, 0], "#d62728"), (eigvals[1], eigvecs[:, 1], "#ff7f0e")]):
        s_len = 2.0 * math.sqrt(val)
        ax2.annotate("", xy=(mean_uv[0] + s_len * vec[0], mean_uv[1] + s_len * vec[1]),
                     xytext=(mean_uv[0] - s_len * vec[0], mean_uv[1] - s_len * vec[1]),
                     arrowprops=dict(arrowstyle="<->", color=col, lw=2.2))
        ax2.text(mean_uv[0] + 1.08 * s_len * vec[0], mean_uv[1] + 1.08 * s_len * vec[1],
                 f"PC{k_pc+1} ({100*var_ratio[k_pc]:.1f}%)", color=col, fontsize=9, fontweight="bold")
    # 6 boundary conditions with non-overlapping label offsets
    offsets = {
        "bc1-nnw": (-6.8, -2.9),
        "bc2-s": (0.6, 0.7),
        "bc3-w": (0.8, 0.5),
        "bc4-e": (-7.8, 1.3),
        "bc5-nw": (0.8, -0.8),
        "bc6-sw": (0.7, 0.5),
    }
    for c in conditions:
        dx_lbl, dy_lbl = offsets.get(c["id"], (0.4, 0.4))
        ax2.scatter([c["u_east_m_s"]], [c["v_north_m_s"]], s=110, color="#00a896", edgecolor="black", lw=1.2, zorder=6)
        ax2.annotate(
            f"{c['id'].upper()}\n{c['speed_10m_m_s']} m/s ({c['share_all_hours_pct']}%)",
            xy=(c["u_east_m_s"], c["v_north_m_s"]),
            xytext=(c["u_east_m_s"] + dx_lbl, c["v_north_m_s"] + dy_lbl),
            fontsize=8.2, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#00a896", alpha=0.92),
            arrowprops=dict(arrowstyle="-", color="#00a896", lw=0.9),
            zorder=7,
        )
    ax2.axhline(0, color="black", lw=0.6, alpha=0.4)
    ax2.axvline(0, color="black", lw=0.6, alpha=0.4)
    ax2.set(xlim=(-14, 16), ylim=(-14, 14), aspect="equal",
            xlabel="Flow velocity East, u (m/s)  [+u = wind from West]",
            ylabel="Flow velocity North, v (m/s)  [+v = wind from South]",
            title="B. Wind Vector PCA & 6 Major CFD Boundary Conditions\n(K-means centroids in 10 m flow-vector space)")
    ax2.grid(alpha=0.2)

    fig_path = CLIMATE / "toronto-wind-rose-pca.png"
    fig.savefig(fig_path, dpi=170)
    plt.close(fig)

    summary = {
        "source": "Open-Meteo Historical Weather API (ERA5 reanalysis)",
        "coordinates": {"lat": LAT, "lon": LON},
        "period": f"{START_DATE} to {END_DATE}",
        "total_hours": int(len(spd)),
        "sailing_hours_apr_nov_08_20": int(sailing.sum()),
        "speed_10m_quantiles_all_m_s": {
            "p10": round(float(np.quantile(spd, 0.10)), 2),
            "p25": round(float(np.quantile(spd, 0.25)), 2),
            "p50": round(float(np.quantile(spd, 0.50)), 2),
            "p75": round(float(np.quantile(spd, 0.75)), 2),
            "p90": round(float(np.quantile(spd, 0.90)), 2),
            "mean": round(float(spd.mean()), 2),
        },
        "pca": {
            "mean_uv_m_s": [round(float(mean_uv[0]), 3), round(float(mean_uv[1]), 3)],
            "explained_variance_ratio": [round(float(var_ratio[0]), 4), round(float(var_ratio[1]), 4)],
            "pc1_vector_uv": [round(float(eigvecs[0, 0]), 4), round(float(eigvecs[1, 0]), 4)],
            "pc2_vector_uv": [round(float(eigvecs[0, 1]), 4), round(float(eigvecs[1, 1]), 4)],
            "pc1_axis_flow_deg": round(float(np.rad2deg(np.arctan2(eigvecs[1, 0], eigvecs[0, 0])) % 180.0), 1),
        },
        "boundary_conditions": conditions,
        "figure": str(fig_path),
    }
    (CLIMATE / "wind-rose-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
