"""Generate publication-ready algorithm flowcharts for Questions 1--4."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon


OUTDIR = Path(__file__).resolve().parent.parent / "论文" / "figure"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["mathtext.fontset"] = "stix"


COLORS = {
    "start": "#DCEFE5",
    "input": "#E7F0FA",
    "process": "#F7F8FA",
    "numerics": "#FFF0D9",
    "decision": "#FBE1E4",
    "output": "#E9E2F5",
    "edge": "#34495E",
}


def box(ax, x, y, w, h, text, kind="process", fontsize=10.4):
    patch = FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle="round,pad=0.018,rounding_size=0.025",
        linewidth=1.45, edgecolor=COLORS["edge"], facecolor=COLORS[kind],
        zorder=3,
    )
    ax.add_patch(patch)
    ax.text(x, y, text, ha="center", va="center", fontsize=fontsize,
            linespacing=1.38, color="#17202A", zorder=4)
    return patch


def diamond(ax, x, y, w, h, text, fontsize=10.2):
    points = [(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)]
    patch = Polygon(points, closed=True, linewidth=1.45,
                    edgecolor=COLORS["edge"], facecolor=COLORS["decision"], zorder=3)
    ax.add_patch(patch)
    ax.text(x, y, text, ha="center", va="center", fontsize=fontsize,
            linespacing=1.35, color="#17202A", zorder=4)
    return patch


def arrow(ax, x1, y1, x2, y2, label=None, label_dx=0.0, label_dy=0.0):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", lw=1.35, color=COLORS["edge"],
                        shrinkA=2, shrinkB=2, mutation_scale=13),
        zorder=2,
    )
    if label:
        ax.text((x1 + x2) / 2 + label_dx, (y1 + y2) / 2 + label_dy, label,
                fontsize=9.3, ha="center", va="center", color="#263238",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.0), zorder=5)


def base(subtitle):
    fig, ax = plt.subplots(figsize=(9.0, 12.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.04)
    ax.axis("off")
    ax.text(0.5, 1.010, subtitle, ha="center", va="top", fontsize=11,
            color="#526777")
    return fig, ax


def save(fig, filename):
    OUTDIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTDIR / filename, dpi=320, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def q1_flowchart():
    fig, ax = base("固定半径 R=2 cm；空间步长 1 mm；计算时段 0–1800 s")
    ys = [0.895, 0.805, 0.708, 0.600, 0.486, 0.367, 0.245, 0.125]
    box(ax, .5, ys[0], .58, .050, "开始", "start", 11)
    box(ax, .5, ys[1], .76, .067,
        "读取附件1：环境温度 $T_{\\infty}(t)$ 与环境含水率 $C_{\\infty}(t)$\n"
        "按时间线性插值，区间外保持端点值", "input")
    box(ax, .5, ys[2], .76, .072,
        "建立 21 个径向节点及半控制体\n"
        "$r_i=i\\Delta r,\\;V_i=(r_{i+1/2}^2-r_{i-1/2}^2)/2$", "process")
    box(ax, .5, ys[3], .82, .083,
        "给定初值与定物性：$T_i(0)=28^\\circ$C，$C_i(0)=2.55$\n"
        "$\\rho=820,\\;c_p=2600,\\;k=0.36,\\;D(C)=7\\!\\times\\!10^{-9}e^{-0.89/C}$", "process", 9.9)
    box(ax, .5, ys[4], .84, .094,
        "逐面计算热/质通量\n内部面采用中心差分（$D$ 取调和平均）；轴心通量为 0\n"
        "表面施加 Robin 条件：$g_T=h(T_\\infty-T_s)$，$g_C=h_m(C_\\infty-C_s)$",
        "numerics", 9.8)
    box(ax, .5, ys[5], .82, .085,
        "对每个控制体作通量守恒，组装 $2N$ 维半离散方程\n"
        "$\\rho c_p\\dot T_i=(r_+g_{T,+}-r_-g_{T,-})/V_i$\n"
        "$\\dot C_i=(r_+g_{C,+}-r_-g_{C,-})/V_i$", "process", 9.6)
    box(ax, .5, ys[6], .78, .075,
        "调用刚性 BDF 积分器\n$\\mathrm{rtol}=2\\times10^{-10}$，"
        "$\\mathrm{atol}_T=10^{-11}$，$\\mathrm{atol}_C=10^{-12}$\n"
        "最大内部步长 1 s，每 1 s 输出", "numerics", 9.5)
    box(ax, .5, ys[7], .82, .080,
        "提取指定时刻与半径的温度/含水率\n写入 result1.xlsx、表1—2及温度/水分时空图", "output")
    for a, b in zip(ys[:-1], ys[1:]):
        arrow(ax, .5, a - .035, .5, b + .044)
    save(fig, "algorithm_q1_fvm_bdf.png")


def q23_flowchart():
    fig, ax = base("Q2 与 Q3 共用空间离散和边界重构，仅积分终止条件不同")
    box(ax, .5, .895, .58, .050, "开始", "start", 11)
    box(ax, .5, .814, .78, .064,
        "读取附件1并构造 $T_{\\infty}(t),C_{\\infty}(t)$ 的分段线性函数", "input")
    box(ax, .5, .726, .82, .072,
        "将 $[0,R]$ 划分为 1600 个 cell-centered 控制体\n"
        "$\\Delta r=12.5\\,\\mu$m；轴心采用偶对称二次重构", "process")
    box(ax, .5, .625, .86, .092,
        "每次残差评估时更新变物性\n"
        "$\\rho=650+128C$，$c_p=1450+2736C/(C+1)$\n"
        "$k=0.21+0.38C/(C+1)$，$D=2.4\\!\\times\\!10^{-3}e^{-0.45/C-3850/T_K}$",
        "process", 9.7)
    box(ax, .5, .510, .86, .096,
        "内部面：$k,D$ 调和平均并中心差分\n"
        "外表面：消去未知表面值，串联半单元阻力与对流阻力\n"
        "$g_T=(T_\\infty-T_N)/(1/h+\\delta/k_b)$，"
        "$g_C=(C_\\infty-C_N)/(1/h_m+\\delta/D_b)$", "numerics", 9.5)
    box(ax, .5, .403, .82, .075,
        "按柱坐标通量守恒组装 $2N$ 维刚性 ODE\n仅标记本单元及左右邻元的 T/C 稀疏 Jacobian 结构", "process")
    diamond(ax, .5, .306, .42, .095, "选择子问题", 10.5)
    box(ax, .255, .202, .40, .092,
        "Q2：积分至 3 h\nRadau，$\\Delta t_{max}=2$ s\n每 1 s 重构并输出", "numerics", 9.7)
    box(ax, .745, .202, .40, .092,
        "Q3：积分至事件\n$\\max_i C_i=0.15$\nRadau，$\\Delta t_{max}=60$ s", "numerics", 9.7)
    box(ax, .5, .085, .86, .070,
        "真实表面值用 Robin 条件回代；输出 result2.xlsx、result3.xlsx、表3—5与时空图",
        "output", 9.8)
    arrow(ax, .5, .868, .5, .848)
    arrow(ax, .5, .780, .5, .764)
    arrow(ax, .5, .687, .5, .670)
    arrow(ax, .5, .576, .5, .558)
    arrow(ax, .5, .461, .5, .444)
    arrow(ax, .5, .363, .5, .352)
    arrow(ax, .40, .283, .255, .250, "Q2", -.015, .012)
    arrow(ax, .60, .283, .745, .250, "Q3", .015, .012)
    arrow(ax, .255, .153, .42, .116)
    arrow(ax, .745, .153, .58, .116)
    save(fig, "algorithm_q2_q3_fvm_radau.png")


def q4_flowchart():
    fig, ax = base("移动边界有限体积全隐式求解；主算例 N=1600，Δt=0.5 s")
    box(ax, .5, .902, .56, .048, "开始", "start", 11)
    box(ax, .5, .830, .84, .060,
        "读取附件1的环境历程与附件2的半径 $R(t)$；统一单位并线性插值", "input", 9.9)
    box(ax, .5, .747, .86, .072,
        "引入随材料收缩的坐标 $\\xi=r/R(t)\\in[0,1]$\n"
        "在固定 $\\xi$ 域划分 1600 个同心环形控制体", "process")
    box(ax, .5, .655, .88, .078,
        "初始化 $Y_i^0=2.55$、$T_i^0=301.15$ K；在新时刻读取 $R^{n+1}$、环境量\n"
        "首步采用后向 Euler，后续采用二阶 BDF2", "process", 9.6)
    box(ax, .5, .556, .88, .078,
        "Picard 迭代：由当前迭代值更新 $D(Y,T)$、$k(Y)$、$C_v(Y)=\\rho_{eq}c_p$\n"
        "用“半单元+对流”串联阻力迭代重构表面 $Y_s,T_s$", "numerics", 9.5)
    box(ax, .5, .458, .88, .077,
        "组装水分三对角系统并用 Thomas 法求 $Y^{n+1,(m+1)}$\n"
        "$\\partial_tY=\\{R^2\\xi\\}^{-1}\\partial_\\xi(\\xi D\\partial_\\xi Y)$", "numerics", 9.5)
    box(ax, .5, .362, .88, .074,
        "以更新后的含水率组装热传导三对角系统并求 $T^{n+1,(m+1)}$\n"
        "$C_v(Y)D_tT=R^{-2}\\xi^{-1}\\partial_\\xi(\\xi k\\partial_\\xi T)$", "numerics", 9.4)
    diamond(ax, .5, .264, .52, .090,
            "$\\max\\!\\left(\\frac{|\\Delta Y|}{10^{-8}+|Y|},"
            "\\frac{|\\Delta T|}{10^{-6}+|T|}\\right)<5\\times10^{-12}$？", 9.5)
    diamond(ax, .5, .157, .46, .082, "$\\max_iY_i^{n+1}\\leq0.15$？", 10)
    box(ax, .5, .057, .88, .064,
        "线性插值得到精确达标时刻；输出 result4.xlsx、诊断表、时空图与网格/时间步收敛表",
        "output", 9.5)
    arrow(ax, .5, .878, .5, .861)
    arrow(ax, .5, .798, .5, .785)
    arrow(ax, .5, .709, .5, .696)
    arrow(ax, .5, .615, .5, .596)
    arrow(ax, .5, .516, .5, .499)
    arrow(ax, .5, .418, .5, .400)
    arrow(ax, .5, .325, .5, .309)
    arrow(ax, .5, .218, .5, .198, "是", .035, 0)
    arrow(ax, .5, .116, .5, .091, "是", .035, 0)
    # Picard non-convergence loop on the left.
    arrow(ax, .24, .264, .105, .264, "否", 0, .020)
    arrow(ax, .105, .264, .105, .556)
    arrow(ax, .105, .556, .055, .556)
    arrow(ax, .055, .556, .055, .458)
    arrow(ax, .055, .458, .060, .458)
    ax.text(.070, .510, "继续迭代", rotation=90, fontsize=9.2, ha="center", va="center")
    # Time-marching loop on the right.
    arrow(ax, .73, .157, .925, .157, "否", 0, .020)
    arrow(ax, .925, .157, .925, .655)
    arrow(ax, .925, .655, .94, .655)
    ax.text(.908, .410, "推进至下一时间步", rotation=90, fontsize=9.2,
            ha="center", va="center")
    save(fig, "algorithm_q4_moving_boundary.png")


if __name__ == "__main__":
    # Q1--Q4 algorithm diagrams are now compact native TikZ vectors embedded
    # in 正式版论文.tex.  Keep the legacy drawing functions only for provenance;
    # running this script must not recreate retired bitmap figures.
    print("Algorithm diagrams are embedded as native TikZ in 正式版论文.tex.")
