# -*- coding: utf-8 -*-
"""
================================================================================
纯 Robin 边界（主方案，非水活度）下，第3问扩散系数含水率指数系数 0.45 的敏感性
对应题目附录3： D = 2.4e-3 * exp(-a/C) * exp(-3850/T),  基准 a0 = 0.45
- problem=3：固定半径 R=0.02 m；纯 Robin 传质边界、无潜热对流温度边界（主方案口径）
- 事件：全域最大干基含水率首次 < 0.15
- 每档同时跑 N=1601 / N=3201 两套网格，主结果取 N=3201，并给出 Δt 网格误差
用法：
    python run_sens_d045.py basecheck   # 基准 801/1601/3201 网格收敛，校验复现论文 Q3
    python run_sens_d045.py all         # 并行扫 12 个相对扰动档 + 基准（两网格），出 csv
    python run_sens_d045.py plot        # 仅依据 csv 重绘柱状图（仿图二）
================================================================================
"""
from __future__ import annotations
import os, sys, csv, json, time, argparse
from pathlib import Path

# 多进程时每个工作进程单线程，避免线程超订
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drying_solver import load_inputs, properties, radial_divergence  # noqa: E402

# ----------------------------- CONFIG（微调区） -----------------------------
SRC_DIR = Path(__file__).resolve().parent
PROJECT = SRC_DIR.parent                     # 支撑材料代码包根 release/code（其下 data/processed/raw-inputs.json）
OUTDIR = PROJECT / "results" / "sens_d045"
PROBLEM = 3                                  # 第3问：固定半径
A_BASE = 0.45                                # 附录3 指数系数基准
N_PTS = 12                                   # 横坐标点数（不含基准0%）
PCT_LO, PCT_HI = -0.50, 0.50                 # 相对扰动范围（与图二一致 -50%~+50%）
N_LO, N_HI = 1601, 3201                      # 两套网格；主结果取 N_HI
RTOL_LO, RTOL_HI = 2.0e-8, 1.0e-10
ATOL_T, ATOL_C = 1.0e-8, 1.0e-10
MAX_STEP_S = 60.0
END_H = 2000.0                               # 积分窗口(h)；正扰动使D骤减、烘干变慢，需足够长
H_T = 25.0                                   # 对流换热 W/(m2 K)
H_M = 8.0e-7                                 # Robin 对流传质 m/s
D_PRE = 2.4e-3                               # D 前因子
E_T = 3850.0                                 # D 温度活化系数 /K
WORKERS = min(30, os.cpu_count() or 4)


def build_sparsity(nodes: int):
    s = lil_matrix((2 * nodes, 2 * nodes), dtype=int)
    for fr in (0, 1):
        for i in range(nodes):
            for j in range(max(0, i - 1), min(nodes, i + 2)):
                s[fr * nodes + i, j] = 1
                s[fr * nodes + i, nodes + j] = 1
    return s.tocsr()


def solve_one(a_value: float, nodes: int, rtol: float,
              atol_t: float = ATOL_T, atol_c: float = ATOL_C,
              max_step_s: float = MAX_STEP_S, end_h: float = END_H) -> dict:
    """单次纯Robin第3问求解；a_value 为 D 中 exp(-a/C) 的系数 a。"""
    environment, radius_fn, _ = load_inputs(PROJECT)
    moving = (PROBLEM == 4)
    n = nodes
    y0 = np.concatenate([np.full(n, 28.0 + 273.15), np.full(n, 2.55)])
    sparsity = build_sparsity(n)

    def radius_at(t: float) -> float:
        if not moving:
            return 0.02
        ct = min(max(t, float(radius_fn.x[0])), float(radius_fn.x[-1]))
        return float(radius_fn(ct))

    def rhs(t, y):
        temp = y[:n]; moist = y[n:]
        rho, cp, k, _ = properties(PROBLEM, moist, temp)   # rho/cp/k 沿用主方案
        c_safe = np.maximum(moist, 1e-8)
        diffus = D_PRE * np.exp(-a_value / c_safe) * np.exp(-E_T / np.maximum(temp, 1.0))
        t_inf, c_inf = environment.values(t)
        mass_flux = -H_M * (moist[-1] - c_inf)             # 纯 Robin，无潜热、无水活度
        dcdt = radial_divergence(moist, diffus, radius_at(t), mass_flux)
        heat = H_T * (t_inf - temp[-1])
        dtdt = radial_divergence(temp, k, radius_at(t), heat) / (rho * cp)
        return np.concatenate([dtdt, dcdt])

    def dry_event(_t, y):
        return float(np.max(y[n:]) - 0.15)
    dry_event.terminal = True
    dry_event.direction = -1.0

    t0 = time.perf_counter()
    res = solve_ivp(rhs, (0.0, end_h * 3600.0), y0, method="BDF", rtol=rtol,
                    atol=np.concatenate([np.full(n, atol_t), np.full(n, atol_c)]),
                    events=dry_event, max_step=max_step_s, jac_sparsity=sparsity)
    wall = time.perf_counter() - t0
    if not res.success:
        raise RuntimeError(res.message)
    if not (len(res.t_events) and len(res.t_events[0])):
        return {"reached": 0, "t_h": None, "nfev": int(res.nfev), "wall": wall}
    return {"reached": 1, "t_h": float(res.t_events[0][0]) / 3600.0,
            "nfev": int(res.nfev), "wall": wall}


def _worker(task):
    p, a = task
    r_lo = solve_one(a, N_LO, RTOL_LO)
    r_hi = solve_one(a, N_HI, RTOL_HI)
    return p, a, r_lo, r_hi


def mode_basecheck():
    print("基准网格收敛校验（a=0.45，纯Robin第3问，应复现论文 57.1768h）")
    ts = {}
    for N, rt in ((801, 1e-9), (1601, 2e-10), (3201, 2e-10)):
        r = solve_one(A_BASE, nodes=N, rtol=rt)
        ts[N] = r["t_h"]
        print(f"   N={N}: t={r['t_h']:.9f} h  nfev={r['nfev']}  {r['wall']:.1f}s")
    order = np.log(abs(ts[801] - ts[1601]) / max(abs(ts[1601] - ts[3201]), 1e-30)) / np.log(2.0)
    print(json.dumps({"t_h": ts, "richardson_order": order}, ensure_ascii=False, indent=2))


def mode_all():
    from multiprocessing import Pool
    OUTDIR.mkdir(parents=True, exist_ok=True)
    pcts = np.linspace(PCT_LO, PCT_HI, N_PTS)              # 12 个相对档（不含0）
    pcts_all = np.concatenate([[0.0], pcts])               # 0=基准
    tasks = [(float(p), A_BASE * (1.0 + float(p))) for p in pcts_all]
    print(f"并行扫描 {len(tasks)} 档（每档 N={N_LO}/{N_HI} 两网格），workers={WORKERS}")
    def f6(x):
        return f"{x:.6f}" if x is not None else "未达标"

    out = {}
    with Pool(processes=WORKERS) as pool:
        for p, a, rlo, rhi in pool.imap_unordered(_worker, tasks):
            out[round(p, 10)] = (a, rlo, rhi)
            tag = "基准" if abs(p) < 1e-12 else f"{p*100:+.2f}%"
            print(f"  {tag:>8}  t{N_LO}={f6(rlo['t_h'])}  t{N_HI}={f6(rhi['t_h'])} h", flush=True)

    a0, b0lo, b0hi = out[0.0]
    if b0lo["t_h"] is None or b0hi["t_h"] is None:
        raise RuntimeError("基准档未达标，请增大 END_H")
    t0_lo, t0_hi = b0lo["t_h"], b0hi["t_h"]

    def diff(v, t0):
        return None if v is None else v - t0

    rows = []
    for p in pcts_all:
        a, rlo, rhi = out[round(float(p), 10)]
        rows.append({
            "pct": float(p), "a": a,
            "t_lo": rlo["t_h"], "t_hi": rhi["t_h"],
            "dt_lo": diff(rlo["t_h"], t0_lo), "dt_hi": diff(rhi["t_h"], t0_hi),
            "nfev_hi": rhi["nfev"], "wall_hi": rhi["wall"],
        })
    rows.sort(key=lambda x: x["pct"])
    csv_path = OUTDIR / "sens_d045.csv"

    def c9(x):
        return "" if x is None else f"{x:.9f}"

    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([f"相对变化pct", "a值", f"t_h@N{N_LO}", f"t_h@N{N_HI}",
                    f"dt_h@N{N_LO}", f"dt_h@N{N_HI}", "nfev_hi", "wall_hi_s"])
        for r in rows:
            w.writerow([f"{r['pct']:.10f}", f"{r['a']:.10f}", c9(r["t_lo"]),
                        c9(r["t_hi"]), c9(r["dt_lo"]), c9(r["dt_hi"]),
                        r["nfev_hi"], f"{r['wall_hi']:.2f}"])
    pert = [r for r in rows if abs(r["pct"]) > 1e-12 and r["dt_lo"] is not None and r["dt_hi"] is not None]
    not_reached = [f"{r['pct']*100:+.1f}%" for r in rows
                   if abs(r["pct"]) > 1e-12 and r["dt_hi"] is None]
    grid_err = max(abs(r["dt_lo"] - r["dt_hi"]) for r in pert) if pert else float("nan")
    if not_reached:
        print("!! 以下档在 END_H 内未达标：", not_reached)
    summary = {
        "a_base": A_BASE, f"t0_h@N{N_LO}": t0_lo, f"t0_h@N{N_HI}": t0_hi,
        "paper_q3_h": 57.1768,
        "nodes": [N_LO, N_HI], "rtol": [RTOL_LO, RTOL_HI], "n_points": N_PTS,
        "max_abs_dt_grid_diff_h": grid_err,
        "pcts": [float(p) for p in pcts],
    }
    (OUTDIR / "运行摘要.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"基准 t0@N{N_HI}={t0_hi:.9f} h；Δt 两网格最大差={grid_err:.6f} h")
    print("写出", csv_path)


def mode_plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    rows = list(csv.DictReader((OUTDIR / "sens_d045.csv").open(encoding="utf-8-sig")))
    base = next(r for r in rows if abs(float(r["相对变化pct"])) < 1e-12)
    t0 = float(base[f"t_h@N{N_HI}"])
    pert = sorted((r for r in rows
                   if abs(float(r["相对变化pct"])) > 1e-12
                   and str(r[f"dt_h@N{N_HI}"]).strip() != ""),
                  key=lambda r: float(r["相对变化pct"]))
    pcts = [float(r["相对变化pct"]) * 100 for r in pert]
    dt = [float(r[f"dt_h@N{N_HI}"]) for r in pert]
    x = np.arange(len(pert))
    labels = [f"{p:+.1f}%" for p in pcts]
    C_RED, C_BLUE, C_GREY = "#dc2f2f", "#2b63e0", "#6b7280"

    fig, ax = plt.subplots(figsize=(14, 7.2))
    for xi, v in zip(x, dt):
        ax.bar(xi, v, width=0.66, color=C_RED if v > 0 else C_BLUE if v < 0 else C_GREY,
               edgecolor="#333", linewidth=0.7, zorder=3)
        span = max(abs(min(dt)), abs(max(dt)))
        off = span * 0.02 + 0.02
        ax.text(xi, v + (off if v >= 0 else -off), f"{v:+.2f} h", ha="center",
                va="bottom" if v >= 0 else "top", fontsize=12)
    # 0% 基准菱形：12 档关于0对称，0% 位于两中央柱之间
    x0 = len(pert) / 2 - 0.5
    ax.scatter([x0], [0], marker="D", s=95, color=C_GREY, zorder=6)
    ax.axhline(0, color="#222", lw=1.3, zorder=2)
    ax.set_xticks(list(x) + [x0])
    ax.set_xticklabels(labels + ["+0%"], fontsize=12.5)
    ax.set_xlim(-0.7, len(pert) - 0.3)
    ax.grid(axis="y", ls="--", alpha=0.35, lw=1); ax.set_axisbelow(True)
    lo, hi = min(min(dt), 0), max(max(dt), 0)
    ax.set_ylim(lo * 1.20 - 0.4, hi * 1.20 + 0.6)
    ax.set_xlabel(r"扩散含水率系数 $a$（$D=2.4\times10^{-3}e^{-a/C}e^{-3850/T}$）相对基准值 $0.45$ 的变化程度",
                  fontsize=14, labelpad=8)
    ax.set_ylabel(r"相对基准烘干时间变化  $\Delta t=t-t_0$ / h", fontsize=14)
    ax.set_title(r"纯 Robin 边界下第3问：扩散系数含水率指数系数 $a=0.45$ 的敏感性", fontsize=17, pad=12)
    ax.text(0.985, 0.955, f"基准工况：$t_0$ = {t0:.3f} h", transform=ax.transAxes,
            ha="right", va="top", fontsize=14,
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=C_GREY, lw=1.2))
    fig.text(0.5, 0.018,
             fr"固定半径（不考虑收缩）、纯 Robin 传质与无潜热对流温度边界（N={N_HI} 高保真，BDF）；红色=烘干时间增加，蓝色=减少",
             ha="center", fontsize=12.5, color="#374151")
    fig.tight_layout(rect=[0, 0.045, 1, 1])
    out = OUTDIR / "fig_sens_d045.png"
    fig.savefig(out, dpi=260, bbox_inches="tight"); plt.close(fig)
    print("saved", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["basecheck", "all", "plot"])
    args = ap.parse_args()
    {"basecheck": mode_basecheck, "all": mode_all, "plot": mode_plot}[args.mode]()
