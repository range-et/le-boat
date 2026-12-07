# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Bounding hydrostatics, sail-sizing, and wind-regime analysis for Love Park (8 in depth limit)."""
from pathlib import Path
import json
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[3]
RUN = REPO / "studies/love-park/wind-study/runs/west-nested-2026-12-05-v2"
OUT = RUN / "report"
OUT.mkdir(parents=True, exist_ok=True)

G = 9.81
RHO_W = 1000.0
RHO_A = 1.225
C_H = 1.10          # Close-hauled heeling force coefficient (soft sails)
C_DRIVE = 0.40      # Reaching/beating net forward drive coefficient
C_F_HULL = 0.008    # Low-Re hull frictional + residual drag coefficient
S_WET_BASE = 0.085  # Approximate wetted surface area (m^2) for 650 mm hull

# Hard depth constraint
POND_DEPTH_MIN_IN = 8.0
POND_DEPTH_MIN_M = POND_DEPTH_MIN_IN * 0.0254  # 0.2032 m
CLEARANCE_M = 0.0332                           # 33.2 mm bottom clearance
T_MAX_M = POND_DEPTH_MIN_M - CLEARANCE_M       # 0.170 m


def hydrostatics(name, beam_m, draft_m, m_hull_rig_kg, m_bulb_kg, z_hull_rig_m=0.085, bulb_r_m=0.015):
    m_tot = m_hull_rig_kg + m_bulb_kg
    vol = m_tot / RHO_W
    l_wl = 0.65
    # Waterplane transverse second moment: I_T = k_wp * (1/12) * L * B^3, k_wp ~ 0.50 for fine yacht lines
    b_wl = 0.94 * beam_m
    i_t = 0.50 * (1.0 / 12.0) * l_wl * (b_wl ** 3)
    bm = i_t / vol
    z_cb = -0.016 * (m_tot / 1.20) ** (1.0 / 3.0)
    z_m = z_cb + bm
    z_bulb = -(draft_m - bulb_r_m)
    z_cg = (m_hull_rig_kg * z_hull_rig_m + m_bulb_kg * z_bulb) / m_tot
    gm = z_m - z_cg
    rm_30 = m_tot * G * gm * math.sin(math.radians(30.0))
    rm_45 = m_tot * G * gm * math.sin(math.radians(45.0))
    z_clr = -0.50 * draft_m
    return {
        "name": name,
        "beam_mm": round(beam_m * 1000, 1),
        "draft_mm": round(draft_m * 1000, 1),
        "m_hull_rig_g": round(m_hull_rig_kg * 1000, 1),
        "m_bulb_g": round(m_bulb_kg * 1000, 1),
        "m_total_g": round(m_tot * 1000, 1),
        "bm_mm": round(bm * 1000, 1),
        "z_cb_mm": round(z_cb * 1000, 1),
        "z_m_mm": round(z_m * 1000, 1),
        "z_bulb_mm": round(z_bulb * 1000, 1),
        "z_cg_mm": round(z_cg * 1000, 1),
        "gm_mm": round(gm * 1000, 1),
        "rm_30_nm": round(rm_30, 4),
        "rm_45_nm": round(rm_45, 4),
        "z_clr_mm": round(z_clr * 1000, 1),
    }


def v_at_heel(rm_nm, area_m2, h_arm_m, heel_deg=30.0):
    denom = 0.5 * RHO_A * C_H * area_m2 * h_arm_m * (math.cos(math.radians(heel_deg)) ** 2)
    return math.sqrt(max(rm_nm, 0.0) / denom)


def boat_speed_light_wind(v_wind, area_m2, m_tot_kg):
    # Scale wetted area with displacement^(2/3)
    s_wet = S_WET_BASE * (m_tot_kg / 1.20) ** (2.0 / 3.0)
    f_drive = 0.5 * RHO_A * (v_wind ** 2) * area_m2 * C_DRIVE
    v_boat = math.sqrt(f_drive / (0.5 * RHO_W * s_wet * C_F_HULL))
    return f_drive, v_boat


def main():
    configs = [
        hydrostatics("DF65 Baseline (330 mm draft)", 0.1165, 0.330, 0.65, 0.55),
        hydrostatics("Shallow DF65 (170 mm, 550 g bulb)", 0.1165, T_MAX_M, 0.65, 0.55),
        hydrostatics("Shallow Heavy Bulb (170 mm, 750 g bulb)", 0.1165, T_MAX_M, 0.65, 0.75),
        hydrostatics("Shallow Wider Hull (170 mm, 140 mm beam, 650 g bulb)", 0.1400, T_MAX_M, 0.65, 0.65),
    ]

    rigs = [
        {"name": "DF65 Stock A-Rig", "area_cm2": 2226, "main_cm2": 1460, "jib_cm2": 766, "mast_mm": 915, "z_ce_mm": 440},
        {"name": "Low-Aspect A-Rig (Primary)", "area_cm2": 2100, "main_cm2": 1375, "jib_cm2": 725, "mast_mm": 760, "z_ce_mm": 355},
        {"name": "Low-Aspect B-Rig (Gust / South)", "area_cm2": 1420, "main_cm2": 930, "jib_cm2": 490, "mast_mm": 615, "z_ce_mm": 295},
    ]

    # Matrix of 30-deg heel wind speeds (m/s)
    heel_matrix = {}
    for cfg in configs:
        heel_matrix[cfg["name"]] = {}
        for rig in rigs:
            h_arm = (rig["z_ce_mm"] - cfg["z_clr_mm"]) / 1000.0
            v30 = v_at_heel(cfg["rm_30_nm"], rig["area_cm2"] / 1e4, h_arm, 30.0)
            heel_matrix[cfg["name"]][rig["name"]] = {
                "h_arm_mm": round(h_arm * 1000, 1),
                "v_heel_30_m_s": round(v30, 2),
                "v_heel_30_kt": round(v30 * 1.94384, 2),
            }

    # Wind regimes derived from our Hawa 3-stage west-wind simulation (median S=0.078-0.094, max S=0.123-0.145 at z=0.5-1m)
    wind_regimes = [
        {"regime": "Low day (west, sheltered)", "v_ref_10m": 2.5, "v_pond_med": 0.22, "v_pond_gust": 0.36, "source": "Scaled from Hawa west-wind run"},
        {"regime": "Average day (west, sheltered)", "v_ref_10m": 5.0, "v_pond_med": 0.43, "v_pond_gust": 0.73, "source": "Hawa west-wind run (z = 0.5-1 m)"},
        {"regime": "High day (west, sheltered)", "v_ref_10m": 11.0, "v_pond_med": 0.95, "v_pond_gust": 1.60, "source": "Scaled from Hawa west-wind run"},
        {"regime": "Unsheltered / south lakefront gust", "v_ref_10m": 8.0, "v_pond_med": 3.20, "v_pond_gust": 4.20, "source": "Estimated (S = 0.40-0.52, unsimulated)"},
    ]

    # Light-wind speed check for Low-Aspect A-Rig (2100 cm^2) on Shallow Wider Hull (1300 g)
    propulsion = []
    for wr in wind_regimes:
        f_d, v_b = boat_speed_light_wind(wr["v_pond_med"], 0.2100, 1.30)
        propulsion.append({
            "regime": wr["regime"],
            "v_pond_med_m_s": wr["v_pond_med"],
            "drive_force_N": round(f_d, 4),
            "est_boat_speed_m_s": round(v_b, 2),
        })

    # --- Plot 1: Stability vs Draft & 30-deg Heel Wind Speed Bounding Chart ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), layout="constrained")

    drafts_mm = np.linspace(120, 350, 100)
    for label, b_m, m_b, col, ls in [
        ("B = 116.5 mm, 550 g bulb (DF65 base)", 0.1165, 0.55, "#1f77b4", "-"),
        ("B = 116.5 mm, 750 g bulb", 0.1165, 0.75, "#ff7f0e", "--"),
        ("B = 140.0 mm, 650 g bulb (wider hull)", 0.1400, 0.65, "#2ca02c", "-"),
    ]:
        rms = [hydrostatics("", b_m, d / 1000.0, 0.65, m_b)["rm_30_nm"] for d in drafts_mm]
        ax1.plot(drafts_mm, rms, label=label, color=col, lw=2.2, ls=ls)
    ax1.axvline(203.2, color="#d62728", lw=1.8, ls=":", label="8 in (203 mm) pond depth barrier")
    ax1.axvline(170.0, color="#9467bd", lw=1.6, ls="-.", label="170 mm max static draft (33 mm clearance)")
    ax1.axvline(330.0, color="#7f7f7f", lw=1.2, ls="--", label="DF65 nominal draft (~330 mm)")
    ax1.axvspan(203.2, 350, color="#d62728", alpha=0.07)
    ax1.set(xlabel="Static draft below waterline (mm)", ylabel="Righting moment at 30 deg heel (N·m)",
            title="A. Righting moment collapse under the 8 in depth barrier", xlim=(120, 350), ylim=(0, 0.85))
    ax1.grid(alpha=0.2)
    ax1.legend(fontsize=8.2, loc="upper left")

    # Panel B: 30-deg heel wind speed vs Sail Area for 170 mm draft configs
    areas_cm2 = np.linspace(1000, 2600, 100)
    # Approximate z_CE scaling with sqrt(A) for fixed aspect ratio
    for label, cfg_idx, mast_scale, col, ls in [
        ("DF65 baseline (330 mm draft, stock AR)", 0, 1.00, "#7f7f7f", "--"),
        ("170 mm, 550 g, stock AR (tall)", 1, 1.00, "#d62728", ":"),
        ("170 mm, 550 g, low AR (-20% mast)", 1, 0.80, "#ff7f0e", "-."),
        ("170 mm, 140 mm beam, 650 g, low AR", 3, 0.80, "#2ca02c", "-"),
    ]:
        cfg = configs[cfg_idx]
        v30s = []
        for a in areas_cm2:
            z_ce = 0.440 * mast_scale * math.sqrt(a / 2226.0)
            h_arm = z_ce - cfg["z_clr_mm"] / 1000.0
            v30s.append(v_at_heel(cfg["rm_30_nm"], a / 1e4, h_arm, 30.0))
        ax2.plot(areas_cm2, v30s, label=label, color=col, lw=2.2, ls=ls)

    ax2.axhspan(0.39, 0.73, color="#17becf", alpha=0.18, label="Simulated west avg pond wind (0.39-0.73 m/s)")
    ax2.axhspan(0.95, 1.60, color="#1f77b4", alpha=0.14, label="Scaled west high-day pond wind (0.95-1.6 m/s)")
    ax2.axhspan(2.50, 4.20, color="#d62728", alpha=0.10, label="Unsheltered / south gust band (2.5-4.2 m/s)")
    ax2.axvline(2226, color="#7f7f7f", lw=1.0, ls=":")
    ax2.axvline(2100, color="#2ca02c", lw=1.3, ls="--")
    ax2.axvline(1420, color="#9467bd", lw=1.3, ls="--")
    ax2.text(2115, 0.25, "Primary A-Low\n(2100 cm²)", fontsize=8, color="#2ca02c")
    ax2.text(1435, 0.25, "Gust B-Low\n(1420 cm²)", fontsize=8, color="#9467bd")
    ax2.set(xlabel="Total sail area (cm²)", ylabel="Wind speed at 30 deg heel, V30 (m/s)",
            title="B. Allowable sail area vs pond wind regimes (30 deg heel limit)", xlim=(1000, 2600), ylim=(0, 6.2))
    ax2.grid(alpha=0.2)
    ax2.legend(fontsize=7.8, loc="upper right")

    fig_path = OUT / "bounding-tradeoffs.png"
    fig.savefig(fig_path, dpi=180)
    plt.close(fig)

    out_data = {
        "depth_barrier_mm": round(POND_DEPTH_MIN_M * 1000, 1),
        "max_static_draft_mm": round(T_MAX_M * 1000, 1),
        "configurations": configs,
        "rigs": rigs,
        "heel_30_matrix": heel_matrix,
        "wind_regimes": wind_regimes,
        "light_wind_propulsion": propulsion,
    }
    (OUT / "bounding-numbers.json").write_text(json.dumps(out_data, indent=2) + "\n")
    print(json.dumps(out_data, indent=2))


if __name__ == "__main__":
    main()
