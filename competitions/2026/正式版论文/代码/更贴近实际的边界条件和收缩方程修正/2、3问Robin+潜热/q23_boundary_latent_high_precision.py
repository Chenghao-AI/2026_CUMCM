# -*- coding: utf-8 -*-
"""Q2-Q3 三种表面边界情景的高精度统一复算。

三种情景只改变表面闭合，内部方程、附件插值、物性、网格和事件判据完全一致：
1. robin_no_latent: 原干基含水率差 Robin 边界，不计潜热；
2. robin_latent_mismatch: 原 Robin 边界机械换算蒡发通量并加入潜热（失配诊断）；
3. modified_oswin_latent: Modified Oswin 水活度气相边界并加入潜热。

生产参数默认 N=1600、Radau、rtol=2e-10、atol(T,C)=(1e-11,1e-12)。
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.sparse import lil_matrix


R = 0.02
T0_C = 28.0
C0 = 2.55
H = 25.0
HM_DRY = 8.0e-7
DRY_THRESHOLD = 0.15
R_V = 461.5
R_DA = 287.05
P_ATM = 101325.0
CP_AIR = 1006.0
LE_AIR = 0.90
EPS_W = R_DA / R_V
RHO_D = (650.0 + 128.0 * C0) / (1.0 + C0)

SCENARIOS = (
    "robin_no_latent",
    "robin_latent_mismatch",
    "modified_oswin_latent",
)
SCENARIO_CN = {
    "robin_no_latent": "原 Robin（不计潜热）",
    "robin_latent_mismatch": "原 Robin + 潜热（失配诊断）",
    "modified_oswin_latent": "Modified Oswin 气相边界 + 潜热",
}


def load_environment(path: Path):
    df = pd.read_excel(path).iloc[:, :3].copy()
    df.columns = ["time_s", "temperature_c", "ambient_moisture"]
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna().sort_values("time_s")
    t = df["time_s"].to_numpy(float)
    te = df["temperature_c"].to_numpy(float)
    w = df["ambient_moisture"].to_numpy(float)
    if len(t) < 2:
        raise ValueError("附件1有效数据不足。")

    def env(tt):
        return (
            float(np.interp(tt, t, te, left=te[0], right=te[-1])),
            float(np.interp(tt, t, w, left=w[0], right=w[-1])),
        )

    return df, env


def properties(c, t_c):
    cs = np.maximum(c, 1.0e-8)
    tk = np.maximum(t_c + 273.15, 1.0)
    rho = 650.0 + 128.0 * cs
    cp = 1450.0 + 2736.0 * cs / (cs + 1.0)
    k = 0.21 + 0.38 * cs / (cs + 1.0)
    d = 2.4e-3 * np.exp(-0.45 / cs) * np.exp(-3850.0 / tk)
    return rho, cp, k, d


def p_sat_pa(t_c):
    return 611.21 * np.exp((18.678 - t_c / 234.5) * (t_c / (257.14 + t_c)))


def latent_heat(t_c):
    return max((2.501 - 0.002361 * float(t_c)) * 1.0e6, 1.0e6)


def ambient_vapor_density(w, t_c):
    pv = P_ATM * max(w, 0.0) / max(EPS_W + max(w, 0.0), 1.0e-30)
    return pv / (R_V * max(t_c + 273.15, 1.0))


def hm_vapor(ts_c, tinf_c):
    tfilm = 0.5 * (ts_c + tinf_c) + 273.15
    rho_air = P_ATM / (R_DA * max(tfilm, 1.0))
    return H / (rho_air * CP_AIR * LE_AIR ** (2.0 / 3.0))


def modified_oswin_aw(c_s, t_s_c):
    """用户确认的三参数式：A=0.1272-0.000742T, B=0.4164+0.001368T。"""
    a = max(0.1272 - 0.000742 * t_s_c, 1.0e-8)
    b = max(0.4164 + 0.001368 * t_s_c, 1.0e-8)
    c_s = max(c_s, 1.0e-10)
    aw = 1.0 / (1.0 + (a / c_s) ** (1.0 / b))
    return min(max(aw, 1.0e-10), 1.0 - 1.0e-10)


def build_grid(n):
    faces = np.linspace(0.0, R, n + 1)
    r = 0.5 * (faces[:-1] + faces[1:])
    rm, rp = faces[:-1], faces[1:]
    vol = 0.5 * (rp * rp - rm * rm)
    return r, rm, rp, vol


def harmonic(a, b):
    return 2.0 * a * b / np.maximum(a + b, 1.0e-300)


def boundary_coefficients(t, c):
    _, _, k, d = properties(c, t)
    kb = max(1.5 * k[-1] - 0.5 * k[-2], 1.0e-300)
    db = max(1.5 * d[-1] - 0.5 * d[-2], 1.0e-300)
    return kb, db


def surface_temperature_from_j(t_last, tinf, kb, delta, jout):
    """利用 L_v=(2.501-0.002361T_s)e6 将热边界线性消元。"""
    alpha = (delta / kb) / (1.0 / H + delta / kb)
    l0, l1 = 2.501e6, 2361.0
    numerator = t_last + alpha * (tinf - t_last - l0 * jout / H)
    denominator = 1.0 - alpha * l1 * jout / H
    return numerator / denominator


def surface_closure(scenario, t, c, tinf, winf, delta):
    kb, db = boundary_coefficients(t, c)
    if scenario == "robin_no_latent":
        gc = (winf - c[-1]) / (1.0 / HM_DRY + delta / db)
        gt = (tinf - t[-1]) / (1.0 / H + delta / kb)
        ts = t[-1] + delta * gt / kb
        cs = c[-1] + delta * gc / db
        return gt, gc, ts, cs, 0.0

    if scenario == "robin_latent_mismatch":
        gc = (winf - c[-1]) / (1.0 / HM_DRY + delta / db)
        cs = c[-1] + delta * gc / db
        rho_s = 650.0 + 128.0 * max(cs, 1.0e-8)
        jout = -rho_s * gc
        ts = surface_temperature_from_j(t[-1], tinf, kb, delta, jout)
        gt = kb * (ts - t[-1]) / delta
        return gt, gc, ts, cs, jout

    if scenario != "modified_oswin_latent":
        raise ValueError(scenario)

    rho_v_inf = ambient_vapor_density(winf, tinf)

    def state_from_j(jout):
        cs = c[-1] - delta * jout / (RHO_D * db)
        ts = surface_temperature_from_j(t[-1], tinf, kb, delta, jout)
        return ts, cs

    def residual(jout):
        ts, cs = state_from_j(jout)
        rho_v_s = modified_oswin_aw(cs, ts) * p_sat_pa(ts) / (R_V * max(ts + 273.15, 1.0))
        return jout - hm_vapor(ts, tinf) * (rho_v_s - rho_v_inf)

    lo, hi = -2.0e-3, 2.0e-3
    flo, fhi = residual(lo), residual(hi)
    for _ in range(12):
        if flo * fhi <= 0.0:
            break
        lo *= 2.0
        hi *= 2.0
        flo, fhi = residual(lo), residual(hi)
    if flo * fhi > 0.0:
        raise RuntimeError("Modified Oswin 表面通量未能括住根。")
    jout = brentq(residual, lo, hi, xtol=2.0e-14, rtol=2.0e-12, maxiter=80)
    ts, cs = state_from_j(jout)
    gc = -jout / RHO_D
    gt = kb * (ts - t[-1]) / delta
    return gt, gc, ts, cs, jout


def jac_sparsity(n):
    s = lil_matrix((2 * n, 2 * n), dtype=np.int8)
    for i in range(n):
        for j in range(max(0, i - 1), min(n, i + 2)):
            s[i, j] = 1
            s[i, n + j] = 1
            s[n + i, j] = 1
            s[n + i, n + j] = 1
    return s.tocsr()


def solve_scenario(scenario, env, n, max_days, rtol, max_step, retain_history):
    r, rm, rp, vol = build_grid(n)
    delta = R - r[-1]
    dr_face = np.diff(r)

    def rhs(tt, y):
        t = y[:n]
        c = np.maximum(y[n:], 1.0e-9)
        tinf, winf = env(tt)
        rho, cp, k, d = properties(c, t)
        kf, df = harmonic(k[:-1], k[1:]), harmonic(d[:-1], d[1:])
        gt = np.zeros(n + 1)
        gc = np.zeros(n + 1)
        gt[1:n] = kf * np.diff(t) / dr_face
        gc[1:n] = df * np.diff(c) / dr_face
        gt[n], gc[n], _, _, _ = surface_closure(scenario, t, c, tinf, winf, delta)
        dtdt = (rp * gt[1:] - rm * gt[:-1]) / vol / (rho * cp)
        dcdt = (rp * gc[1:] - rm * gc[:-1]) / vol
        return np.concatenate([dtdt, dcdt])

    def dry_event(tt, y):
        c = y[n:]
        c_axis = (9.0 * c[0] - c[1]) / 8.0
        return max(float(np.max(c)), float(c_axis)) - DRY_THRESHOLD

    dry_event.terminal = not retain_history
    dry_event.direction = -1.0
    end_s = max_days * 86400.0
    if retain_history:
        early = np.arange(0.0, min(1800.0, end_s) + 0.1, 1.0)
        late = np.arange(1860.0, end_s + 0.1, 300.0)
        t_eval = np.unique(np.r_[early, late, end_s])
    else:
        t_eval = None
    y0 = np.r_[np.full(n, T0_C), np.full(n, C0)]
    atol = np.r_[np.full(n, 1.0e-11), np.full(n, 1.0e-12)]
    started = time.perf_counter()
    sol = solve_ivp(
        rhs,
        (0.0, end_s),
        y0,
        method="Radau",
        rtol=rtol,
        atol=atol,
        max_step=max_step,
        jac_sparsity=jac_sparsity(n),
        events=dry_event,
        t_eval=t_eval,
    )
    wall = time.perf_counter() - started
    if not sol.success:
        raise RuntimeError(f"{scenario}: {sol.message}")
    if not len(sol.t_events[0]):
        raise RuntimeError(f"{scenario}: {max_days:g} d 内未达到全域 C<=0.15。")
    dry_s = float(sol.t_events[0][0])
    out = {
        "scenario": scenario,
        "n_cells": n,
        "drying_time_s": dry_s,
        "drying_time_h": dry_s / 3600.0,
        "nfev": int(sol.nfev),
        "njev": int(sol.njev),
        "nlu": int(sol.nlu),
        "wall_time_s": wall,
    }
    if retain_history:
        ts, cs, jout, qlatent = [], [], [], []
        for j, tt in enumerate(sol.t):
            tcell, ccell = sol.y[:n, j], sol.y[n:, j]
            tinf, winf = env(float(tt))
            _, _, tsj, csj, jj = surface_closure(scenario, tcell, ccell, tinf, winf, delta)
            ts.append(tsj)
            cs.append(csj)
            jout.append(jj)
            qlatent.append(latent_heat(tsj) * jj if scenario != "robin_no_latent" else 0.0)
        out["time_s"] = sol.t
        out["surface_temperature_c"] = np.asarray(ts)
        out["surface_moisture"] = np.asarray(cs)
        out["evaporation_flux_kg_m2_s"] = np.asarray(jout)
        out["latent_flux_w_m2"] = np.asarray(qlatent)
        out["environment_temperature_c"] = np.asarray([env(float(x))[0] for x in sol.t])
    return out


def at_time(t, y, tq):
    return float(np.interp(tq, t, y))


def summarize(histories, convergence):
    base = histories["robin_no_latent"]
    rows = []
    for scenario in SCENARIOS:
        h = histories[scenario]
        t = h["time_s"]
        ts = h["surface_temperature_c"]
        base_same = np.interp(t, base["time_s"], base["surface_temperature_c"])
        early = t <= 1800.0 + 1.0e-9
        i_min = int(np.argmin(ts))
        rows.append({
            "scenario": scenario,
            "scenario_cn": SCENARIO_CN[scenario],
            "minimum_surface_temperature_c": float(ts[i_min]),
            "minimum_time_s": float(t[i_min]),
            "maximum_drop_vs_no_latent_0_1800s_k": float(np.max((base_same - ts)[early])),
            "maximum_drop_vs_no_latent_full_horizon_k": float(np.max(base_same - ts)),
            "surface_temperature_1800s_c": at_time(t, ts, 1800.0),
            "drying_time_s": h["drying_time_s"],
            "drying_time_h": h["drying_time_h"],
            "check_n_cells": convergence[scenario]["n_cells"],
            "drying_time_check_grid_h": convergence[scenario]["drying_time_h"],
            "grid_change_check_to_production_s": h["drying_time_s"] - convergence[scenario]["drying_time_s"],
            "nfev": h["nfev"],
            "wall_time_s": h["wall_time_s"],
        })
    return rows


def save_outputs(outdir, histories, rows, config):
    outdir.mkdir(parents=True, exist_ok=True)
    common_end = max(x["drying_time_s"] for x in histories.values())
    for scenario, h in histories.items():
        mask = h["time_s"] <= common_end
        t = h["time_s"][mask]
        data = {
            "time_s": t,
            "time_h": t / 3600.0,
            "surface_temperature_c": h["surface_temperature_c"][mask],
            "surface_moisture_kg_kg": h["surface_moisture"][mask],
            "evaporation_flux_kg_m2_s": h["evaporation_flux_kg_m2_s"][mask],
            "latent_flux_w_m2": h["latent_flux_w_m2"][mask],
            "environment_temperature_c": h["environment_temperature_c"][mask],
        }
        if t[-1] < common_end:
            data = {k: np.r_[v, np.interp(common_end, h["time_s"], h["surface_temperature_c"] if k == "surface_temperature_c" else
                                          h["surface_moisture"] if k == "surface_moisture_kg_kg" else
                                          h["evaporation_flux_kg_m2_s"] if k == "evaporation_flux_kg_m2_s" else
                                          h["latent_flux_w_m2"] if k == "latent_flux_w_m2" else
                                          h["environment_temperature_c"] if k == "environment_temperature_c" else h["time_s"] / 3600.0 if k == "time_h" else h["time_s"])]
                    for k, v in data.items()}
        pd.DataFrame(data).to_csv(outdir / f"{scenario}_surface_history.csv", index=False, encoding="utf-8-sig")

    pd.DataFrame(rows).to_csv(outdir / "three_scenario_summary.csv", index=False, encoding="utf-8-sig")
    payload = {
        "status": "completed",
        "solver_configuration": config,
        "common_plot_end_s": common_end,
        "common_plot_end_h": common_end / 3600.0,
        "modified_oswin_parameters": {
            "A_T": "0.1272 - 0.000742*T_C",
            "B_T": "0.4164 + 0.001368*T_C",
            "aw": "1/[1+(A/Cs)^(1/B)]",
        },
        "rows": rows,
    }
    (outdir / "three_scenario_summary.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return common_end


def plot_comparison(outdir, histories, common_end, paper_figure=None):
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    colors = {
        "robin_no_latent": "#444444",
        "robin_latent_mismatch": "#d73027",
        "modified_oswin_latent": "#1479c9",
    }
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.0, 7.2), sharex=True,
                                   gridspec_kw={"height_ratios": [1.08, 0.92]})
    for scenario in SCENARIOS:
        h = histories[scenario]
        mask = h["time_s"] <= common_end
        x = h["time_s"][mask] / 3600.0
        y = h["surface_temperature_c"][mask]
        q = h["latent_flux_w_m2"][mask]
        if h["time_s"][mask][-1] < common_end:
            x = np.r_[x, common_end / 3600.0]
            y = np.r_[y, np.interp(common_end, h["time_s"], h["surface_temperature_c"])]
            q = np.r_[q, np.interp(common_end, h["time_s"], h["latent_flux_w_m2"])]
        ax1.plot(x, y, color=colors[scenario], lw=1.35, label=SCENARIO_CN[scenario])
        ax2.plot(x, q, color=colors[scenario], lw=1.25, label=SCENARIO_CN[scenario])
    base = histories["robin_no_latent"]
    mask = base["time_s"] <= common_end
    ax1.plot(base["time_s"][mask] / 3600.0, base["environment_temperature_c"][mask],
             color="#888888", ls="--", lw=1.1, label="烘房温度")
    ax1.axhline(0.0, color="#999999", lw=0.6)
    ax1.set_ylabel("表面温度 / °C")
    ax1.set_title("三种表面边界情景下的蒸发冷却与全程温度响应")
    ax1.grid(alpha=0.22)
    ax1.legend(ncol=2, fontsize=9, loc="best")
    ax2.axhline(0.0, color="#999999", lw=0.6)
    ax2.set_xlabel("时间 / h")
    ax2.set_ylabel("潜热通量 / (W·m$^{-2}$)")
    ax2.grid(alpha=0.22)
    ax2.legend(ncol=2, fontsize=9, loc="best")
    ax2.set_xlim(0.0, 35.0)
    fig.tight_layout()
    target = outdir / "q23_boundary_temperature_comparison.png"
    fig.savefig(target, dpi=300, bbox_inches="tight")
    if paper_figure:
        paper_figure = Path(paper_figure)
        paper_figure.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(paper_figure, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return target


def main():
    here = Path(__file__).resolve().parent
    year_dir = here.parents[2]
    workspace = year_dir.parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default=workspace / "题目" / "附件" / "附件1.xlsx")
    parser.add_argument("--outdir", default=here)
    parser.add_argument("--paper-figure", default=year_dir / "论文" / "figure" / "q23_boundary_temperature_comparison.png")
    parser.add_argument("--n-cells", type=int, default=1600)
    parser.add_argument("--check-cells", type=int, default=800)
    parser.add_argument("--max-days", type=float, default=20.0)
    parser.add_argument("--rtol", type=float, default=2.0e-10)
    parser.add_argument("--max-step", type=float, default=60.0)
    args = parser.parse_args()
    outdir = Path(args.outdir)
    _, env = load_environment(Path(args.env))

    convergence = {}
    for scenario in SCENARIOS:
        print(f"[check {args.check_cells}] {scenario}", flush=True)
        convergence[scenario] = solve_scenario(
            scenario, env, args.check_cells, args.max_days, args.rtol, args.max_step * 2.0, False
        )

    histories = {}
    for scenario in SCENARIOS:
        print(f"[production {args.n_cells}] {scenario}", flush=True)
        histories[scenario] = solve_scenario(
            scenario, env, args.n_cells, args.max_days, args.rtol, args.max_step, True
        )
        print(f"  dry={histories[scenario]['drying_time_h']:.9f} h", flush=True)

    rows = summarize(histories, convergence)
    config = {
        "method": "Radau",
        "production_n_cells": args.n_cells,
        "check_n_cells": args.check_cells,
        "rtol": args.rtol,
        "atol_temperature": 1.0e-11,
        "atol_moisture": 1.0e-12,
        "production_max_step_s": args.max_step,
        "check_max_step_s": args.max_step * 2.0,
        "max_days": args.max_days,
        "drying_event": "max_r C(r,t) <= 0.15 kg/kg",
    }
    common_end = save_outputs(outdir, histories, rows, config)
    plot_path = plot_comparison(outdir, histories, common_end, args.paper_figure)
    print(json.dumps({"status": "completed", "plot": str(plot_path), "rows": rows}, ensure_ascii=False))


if __name__ == "__main__":
    main()
