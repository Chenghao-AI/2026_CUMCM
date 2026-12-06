# -*- coding: utf-8 -*-
"""
汇总 0.45 敏感性最终结果：
- 负6档/基准/+4.55% 取 N=3201（已网格收敛）
- +13.64/+22.73/+31.82/+40.91 取 N=12801 精算值（conv/conv2 真实输出）
- +50% 取 N=12801（conv_d045，完成后填入 BEST_N12801）
生成 sens_d045_final.csv 与仿图二柱状图。
"""
from __future__ import annotations
import csv, sys
from pathlib import Path
import numpy as np

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / "results" / "sens_d045"      # release/code/results/sens_d045（与 run_sens_d045 输出一致）
A_BASE = 0.45
T0 = 57.171489504                       # 基准 N=3201（论文口径 N=1601=57.17823，论文57.1768）

# 大正扰动档的最佳收敛值 (t_h, 采用网格N)，来自 conv/conv2/single50 程序输出，按 linspace(-.5,.5,12) 档位索引
# 档位 i 的 pct=(-11+2i)/22：i=7 +13.64%, i=8 +22.73%, i=9 +31.82%, i=10 +40.91%, i=11 +50%
# +50% 按用户决定采用 N=6401（rtol=2e-8 与 1e-10 仅差8.7s，时间已收敛；不再加密 N=12801）
BEST = {
    7:  (79.994756, 12801),    # +13.636%
    8:  (101.064790, 12801),   # +22.727%
    9:  (128.464536, 12801),   # +31.818%
    10: (164.121687, 12801),   # +40.909%
    11: (218.748271, 6401),    # +50.000%  N=6401
}


def load_n3201():
    rows = []
    with (OUT / "sens_d045.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            p = float(r["相对变化pct"])
            if abs(p) < 1e-12:
                continue
            rows.append({"pct": p, "a": float(r["a值"]),
                         "t3201": float(r["t_h@N3201"]) if r["t_h@N3201"] else None})
    rows.sort(key=lambda x: x["pct"])
    return rows


def build():
    n3201 = load_n3201()
    pcts = np.linspace(-0.5, 0.5, 12)
    rows = []
    for i, p in enumerate(pcts):
        a = A_BASE * (1 + p)
        if i in BEST:
            t, grid = BEST[i]
        else:
            t = n3201[i]["t3201"]; grid = 3201
        rows.append({"pct": float(p), "a": a, "t": t,
                     "dt": None if t is None else t - T0, "grid": grid})
    out_csv = OUT / "sens_d045_final.csv"
    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["相对变化", "a值", "烘干时间t_h", "delta_t_h", "采用网格N"])
        w.writerow(["+0%（基准）", A_BASE, T0, 0.0, 3201])
        for r in rows:
            w.writerow([f"{r['pct']*100:+.2f}%", f"{r['a']:.7f}",
                        "" if r["t"] is None else f"{r['t']:.6f}",
                        "" if r["dt"] is None else f"{r['dt']:.6f}", r["grid"]])
    done = [r for r in rows if r["dt"] is not None]
    missing = [f"{r['pct']*100:+.1f}%" for r in rows if r["dt"] is None]
    print(f"已完成 {len(done)}/12 档；缺：{missing}")
    for r in rows:
        dt = "  精算中" if r["dt"] is None else f"{r['dt']:+8.3f} h"
        ts = "-" if r["t"] is None else f"{r['t']:.4f}"
        print(f"  {r['pct']*100:+6.2f}%  a={r['a']:.5f}  t={ts:>9}  dt={dt}  N={r['grid']}")
    return rows


def plot(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    have = [r for r in rows if r["dt"] is not None]
    miss = [r for r in rows if r["dt"] is None]
    n = len(rows)
    # x 位置：12 档等距；缺失档留空位
    pos = {round(r["pct"], 9): i for i, r in enumerate(rows)}
    C_RED, C_BLUE, C_GREY = "#dc2f2f", "#2b63e0", "#6b7280"
    fig, ax = plt.subplots(figsize=(14.5, 7.4))
    dts = [r["dt"] for r in have]
    span = max(abs(min(dts)), abs(max(dts)))
    for r in have:
        xi = pos[round(r["pct"], 9)]; v = r["dt"]
        ax.bar(xi, v, width=0.66, color=C_RED if v > 0 else C_BLUE,
               edgecolor="#333", linewidth=0.7, zorder=3)
        off = span * 0.02 + 0.4
        ax.text(xi, v + (off if v >= 0 else -off), f"{v:+.2f}", ha="center",
                va="bottom" if v >= 0 else "top", fontsize=11.5)
    for r in miss:
        xi = pos[round(r["pct"], 9)]
        ax.text(xi, 0, "精算中", ha="center", va="center", fontsize=11,
                color=C_GREY, rotation=90)
    x0 = n / 2 - 0.5
    ax.scatter([x0], [0], marker="D", s=95, color=C_GREY, zorder=6)
    ax.axhline(0, color="#222", lw=1.3, zorder=2)
    labels = [f"{r['pct']*100:+.1f}%" for r in rows]
    ax.set_xticks(list(range(n)) + [x0]); ax.set_xticklabels(labels + ["+0%"], fontsize=12)
    ax.set_xlim(-0.7, n - 0.3)
    ax.grid(axis="y", ls="--", alpha=0.35, lw=1); ax.set_axisbelow(True)
    ax.set_ylim(min(dts) * 1.18 - 1, max(dts) * 1.18 + 2)
    ax.set_xlabel(r"扩散含水率系数 $a$（$D=2.4\times10^{-3}e^{-a/C}e^{-3850/T}$）相对基准值 $0.45$ 的变化程度",
                  fontsize=14, labelpad=8)
    ax.set_ylabel(r"相对基准烘干时间变化  $\Delta t=t-t_0$ / h", fontsize=14)
    ax.set_title(r"纯 Robin 边界下第3问：扩散系数含水率指数系数 $a=0.45$ 的敏感性", fontsize=17, pad=12)
    ax.text(0.02, 0.965, f"基准工况：$t_0$ = {T0:.3f} h", transform=ax.transAxes,
            ha="left", va="top", fontsize=14,
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=C_GREY, lw=1.2))
    fig.text(0.5, 0.018,
             r"固定半径、纯 Robin 传质与无潜热对流边界（BDF；负/小正扰动 N=3201，大正扰动加密至 N=6401/12801 收敛）；红=变慢，蓝=变快",
             ha="center", fontsize=12, color="#374151")
    fig.tight_layout(rect=[0, 0.045, 1, 1])
    out = OUT / "fig_sens_d045.png"
    fig.savefig(out, dpi=260, bbox_inches="tight")
    print("saved", out)


if __name__ == "__main__":
    rows = build()
    if "--plot" in sys.argv:
        plot(rows)
