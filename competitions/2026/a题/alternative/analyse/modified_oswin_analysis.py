# -*- coding: utf-8 -*-
"""Modified-Oswin water-activity drying analysis for CUMCM 2026 A Q2/Q3.

The empirical relation supplied by the user is

    Ceq = (a0 + a1*T) * (aw/(1-aw))**(b0 + b1*T),

where T is in degrees Celsius.  It is inverted at the material surface and
coupled to the conservative radial heat/moisture model used by the alternative
route.  Every output is written below ``alternative/analyse``.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import csv
import itertools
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
RESULTS = HERE / "results"
FIGURES = HERE / "figures"
RESULTS.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)
sys.path.insert(0, str(ALT))
import wa_core as base

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


@dataclass(frozen=True)
class OswinParameters:
    a0: float = 0.1272
    a1: float = -0.000742
    b0: float = 0.4164
    b1: float = 0.001368

    def factors(self, name: str, multiplier: float) -> "OswinParameters":
        return replace(self, **{name: getattr(self, name) * multiplier})


PARAMETER_LABELS = {
    "a0": r"$a_0=0.1272$",
    "a1": r"$a_1=-0.000742$",
    "b0": r"$b_0=0.4164$",
    "b1": r"$b_1=0.001368$",
}


def oswin_ab(T_c, p: OswinParameters):
    T = np.asarray(T_c, dtype=float)
    return p.a0 + p.a1 * T, p.b0 + p.b1 * T


def water_activity(C, T_c, p: OswinParameters):
    """Invert Modified Oswin; C is dry-basis kg/kg and T is Celsius."""
    C = np.maximum(np.asarray(C, dtype=float), 1e-12)
    A, B = oswin_ab(T_c, p)
    if np.any(A <= 0.0) or np.any(B <= 0.0):
        raise ValueError(f"nonphysical Modified Oswin coefficients A={A}, B={B}")
    aw = 1.0 / (1.0 + np.power(A / C, 1.0 / B))
    return np.clip(aw, 1e-10, 1.0 - 1e-10)


def equilibrium_moisture(aw, T_c, p: OswinParameters):
    aw = np.clip(np.asarray(aw, dtype=float), 1e-12, 1.0 - 1e-12)
    A, B = oswin_ab(T_c, p)
    if np.any(A <= 0.0) or np.any(B <= 0.0):
        raise ValueError(f"nonphysical Modified Oswin coefficients A={A}, B={B}")
    return A * np.power(aw / (1.0 - aw), B)


def integrate(p: OswinParameters, N=201, end_days=8.0, rtol=1e-8,
              atol_T=1e-7, atol_C=1e-9, max_step_s=300.0,
              return_sol=False):
    env = base.load_environment(PROJECT / "data" / "processed" / "environment.csv")
    r, rf, V, drf, rb = base.stretched_grid(N, 2.5)
    last = N - 1

    def rhs(t, y):
        T = y[:N]
        C = np.maximum(y[N:], 1e-9)
        Tinf, w = env(t)
        rho, cp, k, D = base.properties(C, T)
        aw_s = float(water_activity(C[last:last + 1], T[last], p)[0])
        rvs = aw_s * float(base.p_sat_pa(T[last])) / (base.R_V * (T[last] + 273.15))
        rvi, _, _ = base.ambient_from_w(w, Tinf)
        hm = base.hm_lewis(T[last], Tinf)
        J = hm * (rvs - rvi)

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
        rhs, (0.0, end_days * 86400.0), y0, method="BDF", rtol=rtol,
        atol=np.r_[np.full(N, atol_T), np.full(N, atol_C)], events=dry_event,
        dense_output=return_sol, max_step=max_step_s, jac_sparsity=sparsity.tocsr(),
    )
    wall = time.perf_counter() - started
    if not sol.success:
        raise RuntimeError(sol.message)
    finish = float(sol.t_events[0][0]) if len(sol.t_events[0]) else None
    return {
        "t_dry_s": finish, "t_dry_h": None if finish is None else finish / 3600.0,
        "reached": finish is not None, "nfev": int(sol.nfev), "runtime_s": wall,
        "sol": sol if return_sol else None, "r": r if return_sol else None,
        "V": V if return_sol else None,
    }


def write_csv(path: Path, rows):
    rows = list(rows)
    if not rows:
        return
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def validate_formula(p):
    C = np.geomspace(1e-4, 2.55, 1000)
    diagnostics = []
    for T in (28.0, 40.0, 50.165, 60.0):
        aw = water_activity(C, T, p)
        recovered = equilibrium_moisture(aw, T, p)
        usable = (aw > 1e-8) & (aw < 1 - 1e-8)
        diagnostics.append({
            "T_C": T, "A": float(oswin_ab(T, p)[0]), "B": float(oswin_ab(T, p)[1]),
            "aw_min": float(aw.min()), "aw_max": float(aw.max()),
            "monotone": bool(np.all(np.diff(aw) >= -1e-13)),
            "roundtrip_max_relative_error": float(np.max(np.abs(recovered[usable] - C[usable]) / C[usable])),
        })
    return diagnostics


def mass_balance(result, p):
    finish = result["t_dry_s"]
    times = np.unique(np.r_[np.arange(0.0, finish, 60.0), finish])
    Y = result["sol"].sol(times)
    N = len(result["r"])
    T, C = Y[:N].T, Y[N:].T
    inventory = 2 * math.pi * base.RHO_D * (C @ result["V"])
    env = base.load_environment(PROJECT / "data" / "processed" / "environment.csv")
    flux = np.empty(len(times))
    for i, t in enumerate(times):
        tinf, w = env(float(t))
        aw_s = float(water_activity(C[i, -1:], T[i, -1], p)[0])
        rvs = aw_s * float(base.p_sat_pa(T[i, -1])) / (base.R_V * (T[i, -1] + 273.15))
        rvi, _, _ = base.ambient_from_w(w, tinf)
        flux[i] = base.hm_lewis(T[i, -1], tinf) * (rvs - rvi)
    out = np.r_[0.0, np.cumsum(2 * math.pi * base.R_M * (flux[:-1] + flux[1:]) * 0.5 * np.diff(times))]
    defect = inventory + out - inventory[0]
    loss = inventory[0] - inventory[-1]
    return float(np.max(np.abs(defect)) / loss)


def main():
    p0 = OswinParameters()
    formula_checks = validate_formula(p0)

    convergence = []
    production = None
    for N in (201, 401, 801, 1601):
        r = integrate(p0, N=N, rtol=1e-9 if N >= 801 else 1e-8,
                      atol_T=1e-8 if N >= 801 else 1e-7,
                      atol_C=1e-10 if N >= 801 else 1e-9,
                      return_sol=(N == 1601))
        convergence.append({"nodes": N, "t_dry_h": r["t_dry_h"], "nfev": r["nfev"], "runtime_s": r["runtime_s"]})
        if N == 1601:
            production = r
    assert production is not None and production["reached"]

    # OAT screening: parameter multipliers preserve the sign of a1.
    multipliers = (0.90, 0.95, 1.00, 1.05, 1.10)
    baseline_screen = convergence[0]["t_dry_h"]
    oat = []
    for name in ("a0", "a1", "b0", "b1"):
        for multiplier in multipliers:
            if multiplier == 1.0:
                td = baseline_screen
                runtime = 0.0
                nfev = 0
            else:
                r = integrate(p0.factors(name, multiplier), N=201)
                td, runtime, nfev = r["t_dry_h"], r["runtime_s"], r["nfev"]
            oat.append({
                "parameter": name, "label": PARAMETER_LABELS[name], "multiplier": multiplier,
                "coefficient_value": getattr(p0, name) * multiplier,
                "t_dry_h": td, "delta_from_baseline_h": td - baseline_screen,
                "runtime_s": runtime, "nfev": nfev,
            })

    # Joint corner scenario envelope; this is a parameter-sensitivity envelope,
    # not a confidence interval.
    corners = []
    for signs in itertools.product((0.9, 1.1), repeat=4):
        p = OswinParameters(*(getattr(p0, n) * f for n, f in zip(("a0", "a1", "b0", "b1"), signs)))
        r = integrate(p, N=201)
        corners.append({
            "a0_multiplier": signs[0], "a1_multiplier": signs[1],
            "b0_multiplier": signs[2], "b1_multiplier": signs[3],
            "t_dry_h": r["t_dry_h"], "runtime_s": r["runtime_s"], "nfev": r["nfev"],
        })
    low_corner = min(corners, key=lambda x: x["t_dry_h"])
    high_corner = max(corners, key=lambda x: x["t_dry_h"])

    # Re-evaluate the two screening extremes at higher fidelity.
    refined_extremes = []
    for tag, corner in (("minimum", low_corner), ("maximum", high_corner)):
        factors = [corner[f"{n}_multiplier"] for n in ("a0", "a1", "b0", "b1")]
        p = OswinParameters(*(getattr(p0, n) * f for n, f in zip(("a0", "a1", "b0", "b1"), factors)))
        r = integrate(p, N=801, rtol=1e-9, atol_T=1e-8, atol_C=1e-10)
        refined_extremes.append({"tag": tag, **{f"{n}_multiplier": f for n, f in zip(("a0", "a1", "b0", "b1"), factors)}, "t_dry_h": r["t_dry_h"], "runtime_s": r["runtime_s"]})

    # Local normalized sensitivity to a 5% coefficient multiplier change.
    sensitivity = []
    for name in ("a0", "a1", "b0", "b1"):
        minus = next(x for x in oat if x["parameter"] == name and x["multiplier"] == 0.95)["t_dry_h"]
        plus = next(x for x in oat if x["parameter"] == name and x["multiplier"] == 1.05)["t_dry_h"]
        elasticity = (plus - minus) / (0.10 * baseline_screen)
        vals = [x["t_dry_h"] for x in oat if x["parameter"] == name]
        sensitivity.append({
            "parameter": name, "label": PARAMETER_LABELS[name],
            "normalized_local_sensitivity": elasticity,
            "oat_min_h": min(vals), "oat_max_h": max(vals), "oat_range_h": max(vals) - min(vals),
        })

    # Production fields and water-activity curves.
    finish = production["t_dry_s"]
    profile_times_h = np.array([0.0, 3.0, 12.0, 24.0, 48.0, finish / 3600.0])
    Y = production["sol"].sol(profile_times_h * 3600.0)
    N = len(production["r"])
    Tprof, Cprof = Y[:N].T, Y[N:].T
    profile_rows = []
    for i, th in enumerate(profile_times_h):
        for xi in np.linspace(0.0, 1.0, 101):
            profile_rows.append({
                "time_h": th, "radius_cm": 2.0 * xi,
                "temperature_C": float(np.interp(xi * base.R_M, production["r"], Tprof[i])),
                "moisture_kg_kg": float(np.interp(xi * base.R_M, production["r"], Cprof[i])),
            })
    aw_rows = []
    c_grid = np.linspace(0.03, 0.50, 300)
    for T in (30.0, 40.0, 50.165):
        for C, aw in zip(c_grid, water_activity(c_grid, T, p0)):
            aw_rows.append({"T_C": T, "C_kg_kg": C, "water_activity": float(aw)})

    write_csv(RESULTS / "grid-convergence.csv", convergence)
    write_csv(RESULTS / "oat-sensitivity.csv", oat)
    write_csv(RESULTS / "joint-corner-envelope.csv", corners)
    write_csv(RESULTS / "refined-corner-envelope.csv", refined_extremes)
    write_csv(RESULTS / "local-sensitivity-summary.csv", sensitivity)
    write_csv(RESULTS / "radial-profiles.csv", profile_rows)
    write_csv(RESULTS / "water-activity-curves.csv", aw_rows)

    # Figure 1: formula behavior and equilibrium point.
    fig, ax = plt.subplots(figsize=(8.2, 5.2), constrained_layout=True)
    for T in (30.0, 40.0, 50.165):
        ax.plot(c_grid, water_activity(c_grid, T, p0), lw=2, label=f"T={T:g} ℃")
    _, rh_tail, _ = base.ambient_from_w(base.TAIL_W, base.TAIL_T_C)
    ce_tail = float(equilibrium_moisture(rh_tail, base.TAIL_T_C, p0))
    ax.axhline(rh_tail, color="#374151", ls="--", label=f"尾段环境 RH={rh_tail:.3f}")
    ax.axvline(ce_tail, color="#dc2626", ls=":", label=f"尾段平衡含水率={ce_tail:.3f}")
    ax.axvline(0.15, color="#111827", ls="-.", label="达标阈值 C=0.15")
    ax.set(xlabel="干基含水率 C (kg/kg)", ylabel="水活度 $a_w$", ylim=(0, 1.02), title="Modified Oswin 水活度曲线")
    ax.grid(alpha=.25); ax.legend()
    fig.savefig(FIGURES / "01-water-activity-curves.png", dpi=240); plt.close(fig)

    # Figure 2: OAT curves.
    fig, ax = plt.subplots(figsize=(8.4, 5.2), constrained_layout=True)
    colors = ["#2563eb", "#dc2626", "#059669", "#7c3aed"]
    for color, name in zip(colors, ("a0", "a1", "b0", "b1")):
        rows = [x for x in oat if x["parameter"] == name]
        ax.plot([x["multiplier"] for x in rows], [x["t_dry_h"] for x in rows], "o-", lw=2, color=color, label=PARAMETER_LABELS[name])
    ax.axhline(baseline_screen, color="#6b7280", ls="--", lw=1)
    ax.set(xlabel="参数相对基准倍数", ylabel="干燥时间 (h)", title="Modified Oswin 参数单因素敏感性（N=201筛选）")
    ax.grid(alpha=.25); ax.legend(ncol=2)
    fig.savefig(FIGURES / "02-oat-sensitivity.png", dpi=240); plt.close(fig)

    # Figure 3: sensitivity ranking.
    ranked = sorted(sensitivity, key=lambda x: x["oat_range_h"])
    fig, ax = plt.subplots(figsize=(8.0, 4.8), constrained_layout=True)
    bars = ax.barh([x["label"] for x in ranked], [x["oat_range_h"] for x in ranked], color="#0f766e")
    ax.bar_label(bars, fmt="%.2f h", padding=4)
    ax.set(xlabel="±10% OAT 时间极差 (h)", title="水活度经验系数敏感性排序")
    ax.grid(axis="x", alpha=.25)
    fig.savefig(FIGURES / "03-sensitivity-ranking.png", dpi=240); plt.close(fig)

    # Figure 4: moisture profiles.
    fig, ax = plt.subplots(figsize=(8.2, 5.2), constrained_layout=True)
    for i, th in enumerate(profile_times_h):
        ax.plot(production["r"] * 100.0, Cprof[i], lw=1.8, label=f"{th:.2f} h")
    ax.axhline(.15, color="#111827", ls="--", label="达标阈值")
    ax.set(xlabel="半径位置 (cm)", ylabel="干基含水率 C (kg/kg)", title="高精度径向含水率演化（N=1601）")
    ax.grid(alpha=.25); ax.legend(ncol=2)
    fig.savefig(FIGURES / "04-moisture-profiles.png", dpi=240); plt.close(fig)

    # Figure 5: convergence.
    fig, ax = plt.subplots(figsize=(7.5, 4.6), constrained_layout=True)
    ax.plot([x["nodes"] for x in convergence], [x["t_dry_h"] for x in convergence], "o-", color="#c2410c", lw=2)
    ax.set(xlabel="径向节点数", ylabel="干燥时间 (h)", title="网格收敛性")
    ax.grid(alpha=.25)
    fig.savefig(FIGURES / "05-grid-convergence.png", dpi=240); plt.close(fig)

    balance_relative = mass_balance(production, p0)
    summary = {
        "status": "completed",
        "formula": "Ceq=(a0+a1*T)*(aw/(1-aw))^(b0+b1*T); T in degC",
        "parameters": asdict(p0),
        "backend": "CPU / SciPy sparse BDF / sequential low-memory mode",
        "production": {
            "nodes": 1601, "t_dry_h": production["t_dry_h"], "nfev": production["nfev"],
            "runtime_s": production["runtime_s"], "finish_max_C": float(Cprof[-1].max()),
            "finish_surface_C": float(Cprof[-1, -1]), "controlling_location": "center",
            "mass_balance_relative_defect": balance_relative,
        },
        "tail": {"T_C": base.TAIL_T_C, "humidity_ratio": base.TAIL_W, "RH": rh_tail, "equilibrium_C": ce_tail},
        "formula_checks": formula_checks,
        "grid_convergence": convergence,
        "local_sensitivity": sensitivity,
        "joint_corner_screening_envelope_h": [low_corner["t_dry_h"], high_corner["t_dry_h"]],
        "joint_corner_refined_envelope_h": [refined_extremes[0]["t_dry_h"], refined_extremes[1]["t_dry_h"]],
        "range_type": "parameter-sensitivity scenario envelope, not a confidence interval",
    }
    (RESULTS / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    rank_text = "\n".join(
        f"- {x['parameter']}: ±10% 单因素时间极差 {x['oat_range_h']:.3f} h，局部归一化敏感度 {x['normalized_local_sensitivity']:.4f}。"
        for x in sorted(sensitivity, key=lambda x: abs(x["normalized_local_sensitivity"]), reverse=True)
    )
    report = fr"""# Modified Oswin 水活度路线计算与敏感性报告

## 公式与口径

采用用户给出的关系

$$C_{{eq}}=(0.1272-0.000742T)\left(\frac{{a_w}}{{1-a_w}}\right)^{{0.4164+0.001368T}},$$

并反解为表面水活度。这里 $T$ 必须使用摄氏温度；在 28--60 ℃ 内，$A(T)$、$B(T)$ 均为正，水活度关于含水率单调递增，正反算最大相对误差见 `results/summary.json`。

## 基准结果

- 1601 节点高精度干燥时间：**{production['t_dry_h']:.6f} h（{production['t_dry_h']/24:.4f} d）**。
- 尾段环境：$T_\infty={base.TAIL_T_C:.3f}$ ℃，按含湿比解释得到 $RH_\infty={rh_tail:.6f}$。
- 该公式对应尾段平衡含水率 $C_{{eq}}={ce_tail:.6f}$ kg/kg。
- 达标时最大含水率为 {float(Cprof[-1].max()):.9f}，控制点在圆柱中心；表面含水率为 {float(Cprof[-1,-1]):.6f}。
- 独立通量积分质量守恒相对缺口为 {balance_relative:.3e}。

## 参数敏感性

四个经验系数分别按基准值的 0.90、0.95、1.00、1.05、1.10 倍作单因素扰动，筛选网格为 N=201：

{rank_text}

四参数同时作 ±10% 的全部16个角点组合时，N=201 参数敏感性情景包络为 **{low_corner['t_dry_h']:.3f}--{high_corner['t_dry_h']:.3f} h**；两个极端角点用 N=801 复算后的包络为 **{refined_extremes[0]['t_dry_h']:.3f}--{refined_extremes[1]['t_dry_h']:.3f} h**。该区间是参数扰动情景包络，不是统计置信区间。

## 计算说明

计算使用 CPU 上的 SciPy 稀疏 BDF。预检时可用物理内存约1.52 GB，因此采用顺序低内存模式，没有为了并行速度造成内存交换。详细网格收敛、OAT、联合角点、剖面和水活度曲线均保存在 `results/` 与 `figures/`。
"""
    (HERE / "分析报告.md").write_text(report, encoding="utf-8")
    print(json.dumps({
        "status": "completed", "t_dry_h": production["t_dry_h"],
        "equilibrium_C_tail": ce_tail,
        "refined_joint_envelope_h": summary["joint_corner_refined_envelope_h"],
        "mass_balance_relative_defect": balance_relative,
        "outputs": str(HERE),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
