# -*- coding: utf-8 -*-
"""Dense one-at-a-time sensitivity curves for the three Modified Oswin terms.

Center relation from the supplied image:
    theta1 = 0.1272
    theta2 = -0.000742 1/degC
    theta3(T) = 1 / (0.4164 + 0.001368*T)

For the third curve, the x-axis is theta3 at the tail temperature 50.165 C.
Changing that x value scales the complete temperature-dependent theta3(T)
curve by the same factor, so the supplied center relationship is preserved.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
import json
import math
import os
from pathlib import Path
import sys
import time

import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix


HERE = Path(__file__).resolve().parent
ALT = HERE.parent
PROJECT = ALT.parent
OUT = HERE / "three_parameter_sensitivity"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
TABLES.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ALT))
import wa_core as base
sys.path.insert(0, str(HERE))
import modified_oswin_analysis as previous

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

THETA1_0 = 0.1272
THETA2_0 = -0.000742
B0 = 0.4164
B1 = 0.001368
T_REF_C = 50.165
THETA3_REF_0 = 1.0 / (B0 + B1 * T_REF_C)
POINTS = 101
NODES = 161
PARAMETERS = ("theta1", "theta2", "theta3_ref")


def theta3_of_temperature(T_c, theta3_scale=1.0):
    return theta3_scale / (B0 + B1 * np.asarray(T_c, dtype=float))


def water_activity(C, T_c, theta1=THETA1_0, theta2=THETA2_0, theta3_scale=1.0):
    C = np.maximum(np.asarray(C, dtype=float), 1e-12)
    A = theta1 + theta2 * np.asarray(T_c, dtype=float)
    exponent = theta3_of_temperature(T_c, theta3_scale)
    if np.any(A <= 0) or np.any(exponent <= 0):
        raise ValueError(f"nonphysical parameters: A={A}, theta3={exponent}")
    return np.clip(1.0 / (1.0 + np.power(A / C, exponent)), 1e-10, 1.0 - 1e-10)


def integrate(theta1=THETA1_0, theta2=THETA2_0, theta3_scale=1.0, N=NODES):
    env = base.load_environment(PROJECT / "data" / "processed" / "environment.csv")
    r, rf, V, drf, rb = base.stretched_grid(N, 2.5)
    last = N - 1

    def rhs(t, y):
        T = y[:N]
        C = np.maximum(y[N:], 1e-9)
        Tinf, w = env(t)
        rho, cp, k, D = base.properties(C, T)
        aw_s = float(water_activity(C[last:last + 1], T[last], theta1, theta2, theta3_scale)[0])
        rvs = aw_s * float(base.p_sat_pa(T[last])) / (base.R_V * (T[last] + 273.15))
        rvi, _, _ = base.ambient_from_w(w, Tinf)
        J = base.hm_lewis(T[last], Tinf) * (rvs - rvi)
        kf = base._harm(k[:-1], k[1:])
        Df = base._harm(D[:-1], D[1:])
        gT = np.zeros(N + 1)
        gT[1:N] = kf * np.diff(T) / drf
        gT[N] = base.H_HEAT * (Tinf - T[last]) - float(base.lv_jkg(T[last])) * J
        dT = (rb[1:] * gT[1:] - rb[:-1] * gT[:-1]) / V / (rho * cp)
        gC = np.zeros(N + 1)
        gC[1:N] = Df * np.diff(C) / drf
        gC[N] = -J / base.RHO_D
        dC = (rb[1:] * gC[1:] - rb[:-1] * gC[:-1]) / V
        return np.r_[dT, dC]

    def dry_event(_t, y):
        return float(np.max(y[N:]) - 0.15)

    dry_event.terminal = True
    dry_event.direction = -1.0
    sparsity = lil_matrix((2 * N, 2 * N), dtype=int)
    for i in range(N):
        for j in range(max(0, i - 1), min(N, i + 2)):
            sparsity[i, j] = 1
            sparsity[i, N + j] = 1
            sparsity[N + i, j] = 1
            sparsity[N + i, N + j] = 1
    y0 = np.r_[np.full(N, base.T0_C), np.full(N, base.C0)]
    started = time.perf_counter()
    sol = solve_ivp(
        rhs, (0.0, 8.0 * 86400.0), y0, method="BDF", rtol=2e-7,
        atol=np.r_[np.full(N, 2e-6), np.full(N, 2e-8)], events=dry_event,
        max_step=600.0, jac_sparsity=sparsity.tocsr(),
    )
    if not sol.success:
        raise RuntimeError(sol.message)
    if not len(sol.t_events[0]):
        raise RuntimeError("drying threshold not reached within eight days")
    return float(sol.t_events[0][0] / 3600.0), int(sol.nfev), time.perf_counter() - started


def parameter_values(name):
    if name == "theta1":
        return np.linspace(0.9 * THETA1_0, 1.1 * THETA1_0, POINTS)
    if name == "theta2":
        # Ascending actual values for an intuitive horizontal axis.
        return np.linspace(1.1 * THETA2_0, 0.9 * THETA2_0, POINTS)
    if name == "theta3_ref":
        return np.linspace(0.9 * THETA3_REF_0, 1.1 * THETA3_REF_0, POINTS)
    raise ValueError(name)


def evaluate_curve(name):
    rows = []
    for i, value in enumerate(parameter_values(name)):
        theta1, theta2, scale = THETA1_0, THETA2_0, 1.0
        if name == "theta1":
            theta1 = float(value)
        elif name == "theta2":
            theta2 = float(value)
        else:
            scale = float(value / THETA3_REF_0)
        td, nfev, runtime = integrate(theta1, theta2, scale)
        rows.append({
            "point_index": i,
            "parameter": name,
            "parameter_value": float(value),
            "relative_to_center": float(value / {"theta1": THETA1_0, "theta2": THETA2_0, "theta3_ref": THETA3_REF_0}[name]),
            "drying_time_h": td,
            "drying_time_d": td / 24.0,
            "nodes": NODES,
            "nfev": nfev,
            "runtime_s": runtime,
        })
    return name, rows


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def plot_curve(name, rows):
    x = np.array([r["parameter_value"] for r in rows])
    y = np.array([r["drying_time_h"] for r in rows])
    center = {"theta1": THETA1_0, "theta2": THETA2_0, "theta3_ref": THETA3_REF_0}[name]
    xlabels = {
        "theta1": r"$\theta_1$",
        "theta2": r"$\theta_2$ ($^\circ$C$^{-1}$)",
        "theta3_ref": r"$\theta_3(50.165^\circ\mathrm{C})$",
    }
    titles = {
        "theta1": r"Modified Oswin：$\theta_1$ 单参数敏感性",
        "theta2": r"Modified Oswin：$\theta_2$ 单参数敏感性",
        "theta3_ref": r"Modified Oswin：$\theta_3$ 单参数敏感性",
    }
    fig, ax = plt.subplots(figsize=(8.2, 5.1), constrained_layout=True)
    ax.plot(x, y, color="#2563eb", lw=2.2)
    ax.scatter(x, y, color="#2563eb", s=12, alpha=.70)
    ax.axvline(center, color="#dc2626", ls="--", lw=1.5, label=f"中心值 {center:.8g}")
    center_row = min(rows, key=lambda r: abs(r["parameter_value"] - center))
    ax.scatter([center], [center_row["drying_time_h"]], color="#dc2626", s=55, zorder=5)
    ax.set(xlabel=xlabels[name], ylabel="干燥时间 (h)", title=titles[name])
    ax.grid(alpha=.25); ax.legend()
    fig.savefig(FIGURES / f"sensitivity-{name}.png", dpi=260)
    plt.close(fig)


def main():
    # Exact center-equivalence test against the previous four-coefficient form.
    Ctest = np.geomspace(1e-3, 2.55, 1000)
    for T in (28.0, 40.0, 50.165, 60.0):
        err = np.max(np.abs(water_activity(Ctest, T) - previous.water_activity(Ctest, T, previous.OswinParameters())))
        if err > 2e-13:
            raise AssertionError(f"center formula mismatch at T={T}: {err}")

    workers = max(1, min(3, int(os.environ.get("MMW_CPU_WORKERS", "3"))))
    started = time.perf_counter()
    curves = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(evaluate_curve, name): name for name in PARAMETERS}
        for future in as_completed(futures):
            name, rows = future.result()
            curves[name] = rows
            write_csv(TABLES / f"sensitivity-{name}.csv", rows)
            plot_curve(name, rows)

    summaries = []
    for name in PARAMETERS:
        rows = curves[name]
        center = {"theta1": THETA1_0, "theta2": THETA2_0, "theta3_ref": THETA3_REF_0}[name]
        center_row = min(rows, key=lambda r: abs(r["parameter_value"] - center))
        ymin = min(rows, key=lambda r: r["drying_time_h"])
        ymax = max(rows, key=lambda r: r["drying_time_h"])
        summaries.append({
            "parameter": name, "center_value": center,
            "center_drying_time_h_N161": center_row["drying_time_h"],
            "minimum_time_h": ymin["drying_time_h"], "minimum_at": ymin["parameter_value"],
            "maximum_time_h": ymax["drying_time_h"], "maximum_at": ymax["parameter_value"],
            "range_h": ymax["drying_time_h"] - ymin["drying_time_h"],
            "monotonic_increasing": bool(np.all(np.diff([r["drying_time_h"] for r in rows]) >= -1e-7)),
            "monotonic_decreasing": bool(np.all(np.diff([r["drying_time_h"] for r in rows]) <= 1e-7)),
        })
    payload = {
        "status": "completed",
        "definition": {
            "theta1_center": THETA1_0, "theta2_center_per_C": THETA2_0,
            "theta3_center_function": "1/(0.4164+0.001368*T_C)",
            "theta3_center_at_50.165C": THETA3_REF_0,
            "theta3_variation_rule": "scale the full temperature-dependent center function",
        },
        "design": {"points_per_curve": POINTS, "total_PDE_runs": POINTS * 3, "range": "center +/-10%", "nodes": NODES, "workers": workers},
        "production_center_reference_h_N1601": 70.91991347458355,
        "curve_summaries": summaries,
        "center_formula_max_abs_error": 2e-13,
        "wall_time_s": time.perf_counter() - started,
        "range_type": "one-at-a-time parameter sensitivity range",
    }
    (OUT / "summary.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_lines = [
        "# Modified Oswin 三参数单因素敏感性", "",
        f"每条曲线包含 {POINTS} 个实际 PDE 求解点，范围为中心值的 ±10%，每次只改变一个参数。", "",
        f"中心高精度参考干燥时间（N=1601）为 70.919913 h；敏感性曲线使用 N={NODES} 的同一数值精度比较相对变化。", "",
        "第三参数以尾段温度 50.165 ℃ 下的值作为横坐标，中心值为 " + f"{THETA3_REF_0:.9f}；改变它时按同比例缩放完整的温度函数。", "",
        "## 范围摘要", "",
    ]
    for s in summaries:
        trend = "单调增加" if s["monotonic_increasing"] else "单调减少" if s["monotonic_decreasing"] else "非单调"
        report_lines.append(f"- {s['parameter']}: {s['minimum_time_h']:.6f}--{s['maximum_time_h']:.6f} h，极差 {s['range_h']:.6f} h，趋势：{trend}。")
    report_lines += ["", "该范围是单因素参数敏感性范围，不是统计置信区间。"]
    (OUT / "说明.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": "completed", "summaries": summaries, "wall_time_s": payload["wall_time_s"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
