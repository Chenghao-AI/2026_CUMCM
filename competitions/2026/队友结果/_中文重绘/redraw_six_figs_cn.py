# -*- coding: utf-8 -*-
"""
把队友结果里的 6 张图重绘为中文版（数据完全来自已落盘的 result2/3/4，不重新求解 Q2/Q3；
Q4 两张移动边界图的细腻时空场来自 compute_q4_fields.py 导出的 q4_viz_fields.npz）。

- 4 张 Q2/Q3 图：result2.xlsx（温度/水分浓度两个 sheet）、result3.xlsx
- 2 张 Q4 图：q4_viz_fields.npz（viz_r=201 径向点，与原英文图同分辨率）
- q2_moisture_heatmap / q3_moisture_heatmap / moisture_time_radius_heatmap
  这 3 张含水率热力图叠加白色等高线并内联标注，便于读图。

运行（默认 python 3.14 即可，只需 numpy/pandas/matplotlib/openpyxl）：
    python redraw_six_figs_cn.py
原图英文版本已备份在  原图备份_英文/  下。
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ----------------------------------------------------------------------------
# 可调参数区（微调样式只改这里）
# ----------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
TEAM = HERE.parent  # 队友结果/
Q1_XLSX = TEAM / "问题一" / "result1.xlsx"
Q2_XLSX = TEAM / "问题二" / "result2.xlsx"
Q3_XLSX = TEAM / "问题三" / "result3.xlsx"
Q4_NPZ = HERE / "q4_viz_fields.npz"

DPI_Q23 = 180          # Q2/Q3 图分辨率，与原脚本一致
DPI_Q4 = 200
CN_FONT = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]

# 三张含水率热力图的等高线层级（kg/kg）与样式
CONTOUR_COLOR = "white"
CONTOUR_LW = 0.9
CLABEL_FS = 8
LEVELS_Q1_T = np.arange(29.0, 36.01, 1.0)                   # 温度 ℃：29 ... 36
LEVELS_Q1_C = np.round(np.arange(1.6, 2.41, 0.2), 2)        # 含水率：1.6 ... 2.4
LEVELS_Q2 = np.round(np.arange(1.2, 2.41, 0.2), 2)          # 1.2 ... 2.4
LEVELS_Q3 = np.round(np.arange(0.3, 2.41, 0.3), 2)          # 0.3 ... 2.4
LEVELS_Q4 = np.round(np.arange(0.3, 2.41, 0.3), 2)          # 0.3 ... 2.4

C_BLUE = "#1f77b4"
C_ORANGE = "#ff7f0e"
C_GREEN = "#2ca02c"

plt.rcParams["font.sans-serif"] = CN_FONT
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 12


def load_field(xlsx, sheet=None, time_div=3600.0):
    """time_div=3600 把秒换算成小时；问题一时间轴用秒，传 time_div=1。"""
    df = pd.read_excel(xlsx, sheet_name=sheet) if sheet else pd.read_excel(xlsx)
    t = df.iloc[:, 0].to_numpy(float) / time_div
    r_cm = df.columns[1:].to_numpy().astype(float) if hasattr(df.columns[1:], "to_numpy") \
        else np.asarray(df.columns[1:], dtype=float)
    z = df.iloc[:, 1:].to_numpy(float)
    return t, r_cm, z


def add_contours(ax, x, y, z, levels):
    """x: 横轴坐标(半径cm)，y: 纵轴坐标(时间h)，z 形状 (len(y),len(x))。"""
    XG, YG = np.meshgrid(x, y)
    cs = ax.contour(XG, YG, z, levels=levels, colors=CONTOUR_COLOR,
                    linewidths=CONTOUR_LW, alpha=0.95)
    ax.clabel(cs, inline=True, fontsize=CLABEL_FS, fmt="%.2f", colors=CONTOUR_COLOR)
    return cs


# ----------------------------------------------------------------------------
# 问题一（时间轴为秒 s，常系数模型，前 1800 s）
# ----------------------------------------------------------------------------
def draw_q1():
    ts, r_cm, T = load_field(Q1_XLSX, "温度", time_div=1.0)
    _, _, C = load_field(Q1_XLSX, "水分浓度", time_div=1.0)
    outdir = TEAM / "问题一"

    # 温度热力图 + 等高线
    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(T, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], ts[0], ts[-1]], cmap="viridis")
    add_contours(ax, r_cm, ts, T, LEVELS_Q1_T)
    ax.set_xlabel("半径 $r$ / cm")
    ax.set_ylabel("时间 / s")
    ax.set_title("问题一 温度场 $T(r,t)$ / ℃")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("温度 / ℃")
    fig.tight_layout()
    fig.savefig(outdir / "q1_temperature_heatmap.png", dpi=DPI_Q23)
    plt.close(fig)

    # 含水率热力图 + 等高线
    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(C, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], ts[0], ts[-1]], cmap="viridis")
    add_contours(ax, r_cm, ts, C, LEVELS_Q1_C)
    ax.set_xlabel("半径 $r$ / cm")
    ax.set_ylabel("时间 / s")
    ax.set_title("问题一 含水率场 $C(r,t)$ / (kg/kg)")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("含水率 / (kg/kg)")
    fig.tight_layout()
    fig.savefig(outdir / "q1_moisture_heatmap.png", dpi=DPI_Q23)
    plt.close(fig)
    print("[OK] 问题一 2 张（时间轴单位 s）")


# ----------------------------------------------------------------------------
# 问题二
# ----------------------------------------------------------------------------
def draw_q2():
    th, r_cm, T = load_field(Q2_XLSX, "温度")
    _, _, C = load_field(Q2_XLSX, "水分浓度")
    outdir = TEAM / "问题二"

    # 图1：严格复刻原英文图的 4 条线——左轴 中心温度(蓝实)/表面温度(橙实)，
    # 右轴 中心含水率(蓝虚)/表面含水率(橙虚)；图例只列两条温度（与原图一致）。
    fig, ax = plt.subplots(figsize=(8, 5))
    l_tc, = ax.plot(th, T[:, 0], color=C_BLUE, lw=1.8, ls="-", label="中心温度")
    l_ts, = ax.plot(th, T[:, -1], color=C_ORANGE, lw=1.8, ls="-",
                    label="表面温度（Robin 重构）")
    ax.set_xlabel("时间 / h")
    ax.set_ylabel("温度 / ℃")
    ax.grid(alpha=0.25)
    ax2 = ax.twinx()
    ax2.plot(th, C[:, 0], color=C_BLUE, lw=1.6, ls="--")    # 中心含水率（蓝虚）
    ax2.plot(th, C[:, -1], color=C_ORANGE, lw=1.6, ls="--")  # 表面含水率（橙虚）
    ax2.set_ylabel("含水率 / (kg/kg)")
    ax.legend(handles=[l_tc, l_ts], loc="upper left")
    ax.set_title("问题二 中心/表面演化曲线")
    fig.tight_layout()
    fig.savefig(outdir / "q2_center_surface_history.png", dpi=DPI_Q23)
    plt.close(fig)

    # 图2：含水率热力图 + 等高线
    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(C, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], th[0], th[-1]], cmap="viridis")
    add_contours(ax, r_cm, th, C, LEVELS_Q2)
    ax.set_xlabel("半径 $r$ / cm")
    ax.set_ylabel("时间 / h")
    ax.set_title("问题二 含水率场 $C(r,t)$ / (kg/kg)")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("含水率 / (kg/kg)")
    fig.tight_layout()
    fig.savefig(outdir / "q2_moisture_heatmap.png", dpi=DPI_Q23)
    plt.close(fig)
    print("[OK] 问题二 2 张")


# ----------------------------------------------------------------------------
# 问题三
# ----------------------------------------------------------------------------
def draw_q3():
    th, r_cm, C = load_field(Q3_XLSX)
    t_dry = th[-1]
    outdir = TEAM / "问题三"

    # 图3：烘干判据
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(th, C[:, 0], color=C_BLUE, lw=2, label="中心")
    ax.plot(th, C[:, -1], color=C_ORANGE, lw=2, label="表面（Robin 重构）")
    ax.plot(th, np.max(C, axis=1), color=C_GREEN, ls="--", lw=2, label="输出网格最大值")
    ax.axhline(0.15, color=C_BLUE, ls=":", lw=1.8, label="烘干阈值 0.15")
    ax.axvline(t_dry, color=C_BLUE, ls=":", lw=1.8, label=f"结束时刻 = {t_dry:.3f} h")
    ax.set_xlabel("时间 / h")
    ax.set_ylabel("含水率 / (kg/kg)")
    ax.set_title("问题三 烘干判据")
    ax.grid(alpha=0.25)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(outdir / "q3_center_surface_history.png", dpi=DPI_Q23)
    plt.close(fig)

    # 图4：含水率热力图 + 等高线
    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(C, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], th[0], th[-1]], cmap="viridis")
    add_contours(ax, r_cm, th, C, LEVELS_Q3)
    ax.set_xlabel("半径 $r$ / cm")
    ax.set_ylabel("时间 / h")
    ax.set_title("问题三 含水率场 $C(r,t)$ / (kg/kg)")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("含水率 / (kg/kg)")
    fig.tight_layout()
    fig.savefig(outdir / "q3_moisture_heatmap.png", dpi=DPI_Q23)
    plt.close(fig)
    print(f"[OK] 问题三 2 张（结束时刻 t_dry={t_dry:.3f} h）")


# ----------------------------------------------------------------------------
# 问题四（移动边界）
# ----------------------------------------------------------------------------
def draw_q4():
    d = np.load(Q4_NPZ)
    time_h = d["out_t"] / 3600.0
    radial_cm = d["viz_r"] * 100.0
    radius_cm = d["out_r"] * 100.0
    viz_y = d["viz_y"]          # (n帧, 201) 含水率 kg/kg
    viz_t = d["viz_t"] - 273.15  # (n帧, 201) 温度 ℃
    outdir = TEAM / "问题四"

    TG, RG = np.meshgrid(time_h, radial_cm)  # 形状 (201, n帧)

    # 图5：温度热力图（只中文化，不加等高线）
    fig, ax = plt.subplots(figsize=(9.2, 5.8))
    mesh = ax.pcolormesh(time_h, radial_cm, viz_t.T, shading="auto", cmap="plasma")
    ax.plot(time_h, radius_cm, color="black", lw=1.8, label="表面半径 $R(t)$")
    ax.set_xlabel("时间 / h")
    ax.set_ylabel("距轴心距离 / cm")
    ax.set_title("问题四 移动边界下的温度演化")
    ax.legend(loc="upper right")
    cb = fig.colorbar(mesh, ax=ax)
    cb.set_label("温度 / ℃")
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    fig.savefig(outdir / "temperature_time_radius_heatmap.png", dpi=DPI_Q4)
    plt.close(fig)

    # 图6：含水率热力图 + 等高线
    fig, ax = plt.subplots(figsize=(9.2, 5.8))
    mesh = ax.pcolormesh(time_h, radial_cm, viz_y.T, shading="auto", cmap="viridis")
    cs = ax.contour(TG, RG, viz_y.T, levels=LEVELS_Q4, colors=CONTOUR_COLOR,
                    linewidths=CONTOUR_LW, alpha=0.95)
    ax.clabel(cs, inline=True, fontsize=CLABEL_FS, fmt="%.2f", colors=CONTOUR_COLOR)
    ax.plot(time_h, radius_cm, color="black", lw=1.8, label="表面半径 $R(t)$")
    ax.set_xlabel("时间 / h")
    ax.set_ylabel("距轴心距离 / cm")
    ax.set_title("问题四 移动边界下的含水率演化")
    ax.legend(loc="upper right")
    cb = fig.colorbar(mesh, ax=ax)
    cb.set_label("含水率 / (kg/kg)")
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    fig.savefig(outdir / "moisture_time_radius_heatmap.png", dpi=DPI_Q4)
    plt.close(fig)
    print(f"[OK] 问题四 2 张（帧数={time_h.size}，烘干={float(d['dry_time'])/3600:.3f} h）")


if __name__ == "__main__":
    draw_q1()
    draw_q2()
    draw_q3()
    if Q4_NPZ.exists():
        draw_q4()
    else:
        print("[跳过] 未找到 q4_viz_fields.npz，请先用 mmw-compute 运行 compute_q4_fields.py")
    print("全部完成。")
