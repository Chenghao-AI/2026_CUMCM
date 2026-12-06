# -*- coding: utf-8 -*-
"""
程序2（高空间分辨率版）：问题2 + 问题3
温度/含水率耦合的变系数圆柱径向扩散模型

模型
    rho(C)*cp(C)*dT/dt = (1/r) d/dr [ r*k(C)*dT/dr ]
    dC/dt              = (1/r) d/dr [ r*D(C,T)*dC/dr ]

边界条件
    r=0:  dT/dr = dC/dr = 0
    r=R:  k*dT/dr = H *(T_env - T_s)
          D*dC/dr = HM*(C_env - C_s)

数值方法（相对原程序的重要改进）
1. 内部空间网格由原来的21个节点提高为1600个有限体积单元（默认）。
   R=0.02 m 时，单元宽度约 12.5 um。
2. 使用 cell-centered 保守有限体积法；r=0 的零通量边界严格施加。
3. Robin 边界采用“半单元扩散阻力 + 表面对流/传质阻力”的闭合：
       g_T = (T_env - T_last)/(1/H  + delta/k_b)
       g_C = (C_env - C_last)/(1/HM + delta/D_b)
   其中 delta 是最后一个单元中心到真实表面的距离，k_b、D_b 用二阶外推到表面。
   这种写法不把最后一个单元中心误当成真实表面，尤其适合解析边界附近瞬态。
4. 时间积分使用隐式 L-stable Radau；同时提供局域耦合稀疏 Jacobian 结构，
   适用于约3200维的刚性 ODE 系统。
5. 计算使用1600个内部单元，但 Excel/CSV 仍按题目要求每0.1 cm输出，
   避免生成极大的结果文件。r=0 与 r=R 的输出分别通过对称二次重构和
   Robin 表面重构得到。

依赖
    pip install numpy scipy pandas openpyxl matplotlib
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, FFMpegWriter, PillowWriter
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix

SCRIPT_DIR = Path(__file__).resolve().parent
YEAR_DIR = SCRIPT_DIR.parent
WORKSPACE_ROOT = YEAR_DIR.parents[1]
DEFAULT_ENV = WORKSPACE_ROOT / "题目" / "附件" / "附件1.xlsx"
DEFAULT_OUTDIR = YEAR_DIR / "result"

# =========================
# 1. 几何、网格与初值
# =========================
R = 0.02                  # m
N_CELLS = 1600            # 每个物理场1600个有限体积未知量
OUTPUT_DR = 0.001         # m = 0.1 cm，仅控制结果文件输出间隔
T0 = 28.0                 # °C
C0 = 2.55                 # kg/kg，干基含水率

# Robin 边界参数
H = 25.0                  # W/(m^2 K)
HM = 8.0e-7               # m/s

Q2_END = 3.0 * 3600.0
DRY_THRESHOLD = 0.15
Q2_REPORT_TIMES = np.arange(0.5, 3.0 + 0.001, 0.5) * 3600.0
REPORT_R_CM = np.array([0.0, 0.5, 1.0, 1.5, 2.0])

# 高精度刚性时间积分参数
TIME_METHOD = "Radau"
RTOL = 5.0e-10
ATOL_T = 1.0e-11
ATOL_C = 1.0e-12
Q2_MAX_STEP = 2.0         # s；高精度解析前3小时表面瞬态
Q3_MAX_STEP = 60.0        # s；长期积分仍限制步长以稳定定位达标事件
SAMPLE_CHUNK = 256        # 限制 dense_output 后处理时的峰值内存

# 二维圆截面动画参数（由一维径向解按轴对称重构）
ANIMATION_FRAMES = 180     # 每段动画最多抽取的帧数，避免输出文件过大
ANIMATION_GRID = 241       # 二维圆截面绘图网格数
ANIMATION_FPS = 20         # 动画帧率


def load_environment(path: Path):
    df = pd.read_excel(path)
    if df.shape[1] < 3:
        raise ValueError("附件1至少应有3列：时间、温度、水分浓度。")

    data = df.iloc[:, :3].copy()
    data.columns = ["time_s", "T_env_C", "C_env"]
    for col in data.columns:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna().sort_values("time_s")

    t = data["time_s"].to_numpy(float)
    Te = data["T_env_C"].to_numpy(float)
    Ce = data["C_env"].to_numpy(float)
    if len(t) < 2:
        raise ValueError("附件1中的有效数据点太少。")

    def env(tq: float):
        Tq = np.interp(tq, t, Te, left=Te[0], right=Te[-1])
        Cq = np.interp(tq, t, Ce, left=Ce[0], right=Ce[-1])
        return float(Tq), float(Cq)

    return data, env


def harmonic_mean(a, b):
    a = np.asarray(a)
    b = np.asarray(b)
    return 2.0 * a * b / np.maximum(a + b, 1e-300)


def build_grid(n_cells: int = N_CELLS):
    """1600个 cell-centered 圆柱径向有限体积。"""
    if n_cells < 3:
        raise ValueError("n_cells 至少应为3。")
    faces = np.linspace(0.0, R, n_cells + 1)
    r = 0.5 * (faces[:-1] + faces[1:])
    rm = faces[:-1]
    rp = faces[1:]
    vol = 0.5 * (rp**2 - rm**2)  # 省略公共因子2*pi*L
    return r, rm, rp, vol


def material_properties(C, T_C):
    """附录3经验公式；D 中温度使用 K。支持标量和数组。"""
    Csafe = np.maximum(C, 1e-8)
    T_K = np.maximum(T_C + 273.15, 1.0)

    rho = 650.0 + 128.0 * Csafe
    cp = 1450.0 + 2736.0 * Csafe / (Csafe + 1.0)
    k = 0.21 + 0.38 * Csafe / (Csafe + 1.0)
    D = 2.4e-3 * np.exp(-0.45 / Csafe) * np.exp(-3850.0 / T_K)
    return rho, cp, k, D


def second_order_boundary_value(q_prev, q_last):
    """由最后两个 cell center 线性外推到 r=R；对均匀网格为二阶面值。"""
    return np.maximum(1.5 * q_last - 0.5 * q_prev, 1e-300)


def robin_fluxes(T, C, Tenv, Cenv, r, k, D):
    """
    返回真实外表面 r=R 的 gT=k*dT/dr 与 gC=D*dC/dr。

    最后一个未知量位于 R-dr/2，不把它直接当作表面值；
    通过“半单元内部扩散阻力 + Robin 表面阻力”消元真实表面值。
    """
    delta = R - r[-1]
    kb = second_order_boundary_value(k[-2], k[-1])
    Db = second_order_boundary_value(D[-2], D[-1])

    gT = (Tenv - T[-1]) / (1.0 / H + delta / kb)
    gC = (Cenv - C[-1]) / (1.0 / HM + delta / Db)
    return gT, gC, kb, Db


def make_rhs(env, r, rm, rp, vol):
    n = len(r)
    dr_face = np.diff(r)

    def rhs(t, y):
        T = y[:n]
        C = np.maximum(y[n:], 1e-8)
        Tenv, Cenv = env(t)

        rho, cp, k, D = material_properties(C, T)
        kface = harmonic_mean(k[:-1], k[1:])
        Dface = harmonic_mean(D[:-1], D[1:])

        # gT = k*dT/dr
        gT = np.zeros(n + 1)
        gT[0] = 0.0
        gT[1:n] = kface * (T[1:] - T[:-1]) / dr_face

        # gC = D*dC/dr
        gC = np.zeros(n + 1)
        gC[0] = 0.0
        gC[1:n] = Dface * (C[1:] - C[:-1]) / dr_face

        # 高精度 Robin 外表面通量
        gT[n], gC[n], _, _ = robin_fluxes(T, C, Tenv, Cenv, r, k, D)

        dTdt = (rp * gT[1:] - rm * gT[:-1]) / vol / (rho * cp)
        dCdt = (rp * gC[1:] - rm * gC[:-1]) / vol
        return np.concatenate([dTdt, dCdt])

    return rhs


def make_jac_sparsity(n: int):
    """
    每个控制体只与自身及左右相邻单元的 T/C 耦合。
    给 Radau 提供稀疏结构，可显著降低3200维系统的数值 Jacobian 成本。
    """
    S = lil_matrix((2 * n, 2 * n), dtype=np.int8)
    for i in range(n):
        for j in range(max(0, i - 1), min(n, i + 2)):
            S[i, j] = 1
            S[i, n + j] = 1
            S[n + i, j] = 1
            S[n + i, n + j] = 1
    return S.tocsr()


def initial_state(n):
    return np.concatenate([np.full(n, T0), np.full(n, C0)])


def axis_value_from_cells(field):
    """利用 r=0 偶对称性作二次重构：f(0)=(9 f_0-f_1)/8。"""
    return (9.0 * field[..., 0] - field[..., 1]) / 8.0


def surface_values_from_cells(T_last, C_last, T_prev, C_prev, Tenv, Cenv, delta):
    """向量化重构真实表面 T_s, C_s，用于输出，而非求解未知量。"""
    _, _, k_last, D_last = material_properties(C_last, T_last)
    _, _, k_prev, D_prev = material_properties(C_prev, T_prev)
    kb = second_order_boundary_value(k_prev, k_last)
    Db = second_order_boundary_value(D_prev, D_last)

    gT = (Tenv - T_last) / (1.0 / H + delta / kb)
    gC = (Cenv - C_last) / (1.0 / HM + delta / Db)
    Ts = T_last + gT * delta / kb
    Cs = C_last + gC * delta / Db
    return Ts, Cs


def sample_cell_fields(Tcells, Ccells, times, r, env, r_out):
    """把 cell-centered 解重构/插值到题目要求的物理半径，包括 r=0 和 r=R。"""
    m = Tcells.shape[0]
    nr = len(r_out)
    Tout = np.empty((m, nr), dtype=float)
    Cout = np.empty((m, nr), dtype=float)

    tol = 1e-14
    axis_mask = np.abs(r_out) <= tol
    surf_mask = np.abs(r_out - R) <= tol
    mid_mask = ~(axis_mask | surf_mask)

    # 内部点：在相邻 cell centers 间线性插值（二阶空间精度的一致后处理）
    if np.any(mid_mask):
        rq = r_out[mid_mask]
        idx = np.searchsorted(r, rq, side="right") - 1
        idx = np.clip(idx, 0, len(r) - 2)
        w = (rq - r[idx]) / (r[idx + 1] - r[idx])
        Tout[:, mid_mask] = (1.0 - w) * Tcells[:, idx] + w * Tcells[:, idx + 1]
        Cout[:, mid_mask] = (1.0 - w) * Ccells[:, idx] + w * Ccells[:, idx + 1]

    # 轴心：利用对称性二次重构
    if np.any(axis_mask):
        Tout[:, axis_mask] = axis_value_from_cells(Tcells)[:, None]
        Cout[:, axis_mask] = axis_value_from_cells(Ccells)[:, None]

    # 真实外表面：由 Robin 条件重构，不把最后一个 cell center 当作 surface
    if np.any(surf_mask):
        Tenv = np.empty(m)
        Cenv = np.empty(m)
        for i, tt in enumerate(times):
            Tenv[i], Cenv[i] = env(float(tt))
        delta = R - r[-1]
        Ts, Cs = surface_values_from_cells(
            Tcells[:, -1], Ccells[:, -1],
            Tcells[:, -2], Ccells[:, -2],
            Tenv, Cenv, delta
        )
        Tout[:, surf_mask] = Ts[:, None]
        Cout[:, surf_mask] = Cs[:, None]

    return Tout, Cout


def sample_solution(sol, times, r, env, r_out):
    """分块调用 dense output，避免一次生成 3200 x 数万时刻的大数组。"""
    n = len(r)
    Tout = np.empty((len(times), len(r_out)), dtype=float)
    Cout = np.empty_like(Tout)

    for start in range(0, len(times), SAMPLE_CHUNK):
        stop = min(start + SAMPLE_CHUNK, len(times))
        tt = times[start:stop]
        Y = sol.sol(tt)
        Tcells = Y[:n].T
        Ccells = Y[n:].T
        Tq, Cq = sample_cell_fields(Tcells, Ccells, tt, r, env, r_out)
        Tout[start:stop] = Tq
        Cout[start:stop] = Cq
    return Tout, Cout


def solve_q2(env, n_cells=N_CELLS):
    r, rm, rp, vol = build_grid(n_cells)
    n = len(r)
    atol = np.concatenate([np.full(n, ATOL_T), np.full(n, ATOL_C)])

    sol = solve_ivp(
        make_rhs(env, r, rm, rp, vol),
        (0.0, Q2_END),
        initial_state(n),
        method=TIME_METHOD,
        dense_output=True,
        jac_sparsity=make_jac_sparsity(n),
        rtol=RTOL,
        atol=atol,
        max_step=Q2_MAX_STEP,
    )
    if not sol.success:
        raise RuntimeError(sol.message)

    t_out = np.arange(0.0, Q2_END + 1.0, 1.0)
    r_out = np.arange(0.0, R + 0.5 * OUTPUT_DR, OUTPUT_DR)
    T, C = sample_solution(sol, t_out, r, env, r_out)
    return r_out, t_out, T, C


def solve_q3(env, max_days=35.0, n_cells=N_CELLS):
    r, rm, rp, vol = build_grid(n_cells)
    n = len(r)
    rhs = make_rhs(env, r, rm, rp, vol)
    atol = np.concatenate([np.full(n, ATOL_T), np.full(n, ATOL_C)])

    def dry_event(t, y):
        Ccells = y[n:]
        Caxis = axis_value_from_cells(Ccells)
        return max(float(np.max(Ccells)), float(Caxis)) - DRY_THRESHOLD

    dry_event.terminal = True
    dry_event.direction = -1

    sol = solve_ivp(
        rhs,
        (0.0, max_days * 24.0 * 3600.0),
        initial_state(n),
        method=TIME_METHOD,
        events=dry_event,
        dense_output=True,
        jac_sparsity=make_jac_sparsity(n),
        rtol=RTOL,
        atol=atol,
        max_step=Q3_MAX_STEP,
    )
    if not sol.success:
        raise RuntimeError(sol.message)
    if len(sol.t_events[0]) == 0:
        Ccells = sol.y[n:, -1]
        maxC = max(float(np.max(Ccells)), float(axis_value_from_cells(Ccells)))
        raise RuntimeError(
            f"在 {max_days:g} 天内未达到 C<=0.15；末时刻最大C={maxC:.6f}。"
            "请增大 --max-days，或核对表面传质边界参数HM。"
        )

    t_dry = float(sol.t_events[0][0])
    t_out = np.arange(0.0, np.floor(t_dry / 60.0) * 60.0 + 0.1, 60.0)
    if len(t_out) == 0:
        t_out = np.array([0.0])
    if t_dry - t_out[-1] > 1e-6:
        t_out = np.append(t_out, t_dry)

    r_out = np.arange(0.0, R + 0.5 * OUTPUT_DR, OUTPUT_DR)
    T, C = sample_solution(sol, t_out, r, env, r_out)
    return r_out, t_out, T, C, t_dry


def dataframe_for_excel(t, r, field):
    cols = ["时间/s"] + [f"{x*100:.1f}" for x in r]
    arr = np.column_stack([t, field])
    df = pd.DataFrame(arr, columns=cols)
    df["时间/s"] = df["时间/s"].round(4)
    for col in cols[1:]:
        df[col] = df[col].round(4)
    return df


def extract_report(t, r, field, report_times, report_r_cm, time_unit="s"):
    r_cm = r * 100.0
    rows = []
    for tt in report_times:
        vals = np.array([
            np.interp(tt, t, field[:, j]) for j in range(field.shape[1])
        ])
        vals_r = np.interp(report_r_cm, r_cm, vals)
        time_value = tt / 3600.0 if time_unit == "h" else tt
        rows.append([time_value] + list(vals_r))

    first = "时间/h" if time_unit == "h" else "时间/s"
    cols = [first] + [f"{x:g} cm" for x in report_r_cm]
    return pd.DataFrame(rows, columns=cols).round(4)


def _animation_frame_indices(n_times: int, max_frames: int = ANIMATION_FRAMES):
    """从全部输出时刻中等间隔抽帧，并确保包含首末时刻。"""
    if n_times <= 1:
        return np.array([0], dtype=int)
    n_keep = min(int(max_frames), n_times)
    return np.unique(np.linspace(0, n_times - 1, n_keep).round().astype(int))


def save_2d_radial_animation(outdir, stem, t, r, T, C,
                             max_frames=ANIMATION_FRAMES,
                             grid_n=ANIMATION_GRID,
                             fps=ANIMATION_FPS):
    """
    将轴对称径向解 T(r,t), C(r,t) 重构为圆柱横截面的二维场动画。

    优先保存 MP4（若系统安装 ffmpeg）；否则自动回退到 GIF/Pillow，
    因而无需为了动画额外修改 PDE 求解部分。
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    frame_idx = _animation_frame_indices(len(t), max_frames=max_frames)
    extent_cm = R * 100.0
    x = np.linspace(-R, R, int(grid_n))
    y = np.linspace(-R, R, int(grid_n))
    X, Y = np.meshgrid(x, y, indexing="xy")
    RR = np.sqrt(X**2 + Y**2)
    inside = RR <= R
    rr_inside = RR[inside]

    # 全程固定色标：不同时间帧之间的颜色可以直接比较。
    Tmin, Tmax = float(np.nanmin(T)), float(np.nanmax(T))
    Cmin, Cmax = float(np.nanmin(C)), float(np.nanmax(C))
    if np.isclose(Tmin, Tmax):
        Tmax = Tmin + 1e-12
    if np.isclose(Cmin, Cmax):
        Cmax = Cmin + 1e-12

    def radial_to_2d(profile):
        arr = np.full(RR.shape, np.nan, dtype=float)
        arr[inside] = np.interp(rr_inside, r, profile)
        return arr

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.8), constrained_layout=True)
    axT, axC = axes

    Timg0 = radial_to_2d(T[frame_idx[0]])
    Cimg0 = radial_to_2d(C[frame_idx[0]])
    imT = axT.imshow(
        Timg0, origin="lower", extent=[-extent_cm, extent_cm, -extent_cm, extent_cm],
        vmin=Tmin, vmax=Tmax, interpolation="bilinear"
    )
    imC = axC.imshow(
        Cimg0, origin="lower", extent=[-extent_cm, extent_cm, -extent_cm, extent_cm],
        vmin=Cmin, vmax=Cmax, interpolation="bilinear"
    )

    for ax in axes:
        ax.set_aspect("equal")
        ax.set_xlabel("x / cm")
        ax.set_ylabel("y / cm")
        # 明确标出真实圆柱外表面。
        circle = plt.Circle((0.0, 0.0), extent_cm, fill=False, linewidth=1.0)
        ax.add_patch(circle)

    axT.set_title("Temperature T(x,y,t)")
    axC.set_title("Moisture C(x,y,t)")
    fig.colorbar(imT, ax=axT, shrink=0.88, label="Temperature / °C")
    fig.colorbar(imC, ax=axC, shrink=0.88, label="Moisture / (kg/kg)")
    title = fig.suptitle("")

    def update(k):
        i = int(frame_idx[k])
        imT.set_data(radial_to_2d(T[i]))
        imC.set_data(radial_to_2d(C[i]))
        title.set_text(f"Axisymmetric 2D cross-section   t = {t[i]/3600.0:.3f} h")
        return imT, imC, title

    ani = FuncAnimation(fig, update, frames=len(frame_idx), interval=1000.0 / fps,
                        blit=False, repeat=True)

    # MP4 文件通常更小；没有 ffmpeg 时自动生成 GIF，保证脚本可直接运行。
    if FFMpegWriter.isAvailable():
        outpath = outdir / f"{stem}_temperature_moisture_2d.mp4"
        ani.save(outpath, writer=FFMpegWriter(fps=fps, bitrate=2400), dpi=130)
    else:
        outpath = outdir / f"{stem}_temperature_moisture_2d.gif"
        ani.save(outpath, writer=PillowWriter(fps=fps), dpi=105)

    plt.close(fig)
    print(f"二维温度/水分演化动画已保存: {outpath}")
    return outpath


def save_q2_plots(outdir, t, r, T, C):
    r_cm = r * 100.0
    th = t / 3600.0

    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(T, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], th[0], th[-1]])
    ax.set_xlabel("Radius r / cm")
    ax.set_ylabel("Time / h")
    ax.set_title("Q2 Temperature T(r,t) / °C")
    fig.colorbar(im, ax=ax, label="Temperature / °C")
    fig.tight_layout()
    fig.savefig(outdir / "q2_temperature_heatmap.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(C, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], th[0], th[-1]])
    ax.set_xlabel("Radius r / cm")
    ax.set_ylabel("Time / h")
    ax.set_title("Q2 Moisture C(r,t) / (kg/kg)")
    fig.colorbar(im, ax=ax, label="Moisture / (kg/kg)")
    fig.tight_layout()
    fig.savefig(outdir / "q2_moisture_heatmap.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(th, T[:, 0], label="T center")
    ax.plot(th, T[:, -1], label="T surface (Robin reconstructed)")
    ax.set_xlabel("Time / h")
    ax.set_ylabel("Temperature / °C")
    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")
    ax2 = ax.twinx()
    ax2.plot(th, C[:, 0], linestyle="--", label="C center")
    ax2.plot(th, C[:, -1], linestyle="--", label="C surface (Robin reconstructed)")
    ax2.set_ylabel("Moisture / (kg/kg)")
    fig.suptitle("Q2 Center/surface histories")
    fig.tight_layout()
    fig.savefig(outdir / "q2_center_surface_history.png", dpi=180)
    plt.close(fig)


def save_q3_plots(outdir, t, r, C, t_dry):
    r_cm = r * 100.0
    th = t / 3600.0

    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(C, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], th[0], th[-1]])
    ax.set_xlabel("Radius r / cm")
    ax.set_ylabel("Time / h")
    ax.set_title("Q3 Moisture C(r,t) / (kg/kg)")
    fig.colorbar(im, ax=ax, label="Moisture / (kg/kg)")
    fig.tight_layout()
    fig.savefig(outdir / "q3_moisture_heatmap.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(th, C[:, 0], label="Center")
    ax.plot(th, C[:, -1], label="Surface (Robin reconstructed)")
    ax.plot(th, np.max(C, axis=1), linestyle="--", label="Maximum on output grid")
    ax.axhline(DRY_THRESHOLD, linestyle=":", label="Drying threshold 0.15")
    ax.axvline(t_dry / 3600.0, linestyle=":", label=f"End={t_dry/3600:.3f} h")
    ax.set_xlabel("Time / h")
    ax.set_ylabel("Moisture / (kg/kg)")
    ax.set_title("Q3 Drying criterion")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(outdir / "q3_center_surface_history.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default=DEFAULT_ENV, help="附件1.xlsx路径")
    parser.add_argument("--outdir", default=DEFAULT_OUTDIR, help="输出文件夹")
    parser.add_argument("--max-days", type=float, default=35.0,
                        help="问题3搜索烘干结束时刻的最大天数")
    parser.add_argument("--n-cells", type=int, default=N_CELLS,
                        help="内部有限体积单元数，默认1600")
    parser.add_argument("--animation-frames", type=int, default=ANIMATION_FRAMES,
                        help="每段二维动画最多帧数，默认180")
    parser.add_argument("--animation-grid", type=int, default=ANIMATION_GRID,
                        help="二维圆截面绘图网格数，默认241")
    parser.add_argument("--no-animation", action="store_true",
                        help="关闭二维温度/水分演化动画输出")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    _, env = load_environment(Path(args.env))

    print(f"内部有限体积单元数: {args.n_cells}")
    print(f"平均空间步长: {R/args.n_cells:.6e} m = {R/args.n_cells*1e6:.3f} um")
    print(f"时间积分器: {TIME_METHOD}, rtol={RTOL:g}")
    print("Robin边界: 半单元扩散阻力 + 表面阻力 + 二阶面系数外推")

    # 问题2
    r2, t2, T2, C2 = solve_q2(env, n_cells=args.n_cells)
    with pd.ExcelWriter(outdir / "result2.xlsx", engine="openpyxl") as writer:
        dataframe_for_excel(t2, r2, T2).to_excel(writer, sheet_name="温度", index=False)
        dataframe_for_excel(t2, r2, C2).to_excel(writer, sheet_name="水分浓度", index=False)

    table3 = extract_report(t2, r2, T2, Q2_REPORT_TIMES, REPORT_R_CM, time_unit="h")
    table4 = extract_report(t2, r2, C2, Q2_REPORT_TIMES, REPORT_R_CM, time_unit="h")
    table3.to_csv(outdir / "q2_table3_temperature.csv", index=False, encoding="utf-8-sig")
    table4.to_csv(outdir / "q2_table4_moisture.csv", index=False, encoding="utf-8-sig")
    save_q2_plots(outdir, t2, r2, T2, C2)
    if not args.no_animation:
        save_2d_radial_animation(
            outdir, "q2", t2, r2, T2, C2,
            max_frames=args.animation_frames, grid_n=args.animation_grid
        )

    # 问题3
    r3, t3, T3, C3, t_dry = solve_q3(env, max_days=args.max_days, n_cells=args.n_cells)
    dataframe_for_excel(t3, r3, C3).to_excel(outdir / "result3.xlsx", index=False)

    report_times = np.arange(6.0 * 3600.0, t_dry, 6.0 * 3600.0)
    if len(report_times) == 0 or abs(report_times[-1] - t_dry) > 1e-6:
        report_times = np.append(report_times, t_dry)
    table5 = extract_report(t3, r3, C3, report_times, REPORT_R_CM, time_unit="h")
    table5.to_csv(outdir / "q3_table5_moisture.csv", index=False, encoding="utf-8-sig")
    save_q3_plots(outdir, t3, r3, C3, t_dry)
    if not args.no_animation:
        save_2d_radial_animation(
            outdir, "q3", t3, r3, T3, C3,
            max_frames=args.animation_frames, grid_n=args.animation_grid
        )

    with open(outdir / "drying_time.txt", "w", encoding="utf-8") as f:
        f.write(f"烘干结束时间 = {t_dry:.6f} s\n")
        f.write(f"烘干结束时间 = {t_dry/3600.0:.6f} h\n")
        f.write(f"烘干结束时间 = {t_dry/86400.0:.6f} d\n")
        f.write(f"判据: max_r C(r,t) <= {DRY_THRESHOLD}\n")
        f.write(f"内部有限体积单元数: {args.n_cells}\n")
        f.write(f"边界参数: H={H} W/(m^2 K), HM={HM} m/s\n")
        f.write("Robin离散: 半单元扩散阻力 + 表面阻力 + 二阶面系数外推\n")

    summary = {
        "status": "completed",
        "questions": "Q2-Q3",
        "method": TIME_METHOD,
        "n_cells": args.n_cells,
        "rtol": RTOL,
        "atol_temperature": ATOL_T,
        "atol_moisture": ATOL_C,
        "q2_max_step_s": Q2_MAX_STEP,
        "q3_max_step_s": Q3_MAX_STEP,
        "q3_drying_time_s": float(t_dry),
        "q3_drying_time_h": float(t_dry / 3600.0),
        "q2_terminal_center_temperature_C": float(T2[-1, 0]),
        "q2_terminal_surface_temperature_C": float(T2[-1, -1]),
        "q2_terminal_center_moisture": float(C2[-1, 0]),
        "q2_terminal_surface_moisture": float(C2[-1, -1]),
        "q3_terminal_center_moisture": float(C3[-1, 0]),
        "q3_terminal_surface_moisture": float(C3[-1, -1]),
    }
    (outdir / "q23_radau_run_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n=== 表3：3小时内药材温度 / °C ===")
    print(table3.to_string(index=False))
    print("\n=== 表4：3小时内药材水分浓度 / (kg/kg) ===")
    print(table4.to_string(index=False))
    print(f"\n=== 问题3烘干结束时间：{t_dry/3600.0:.6f} h = {t_dry/86400.0:.6f} d ===")
    print("表5已保存为 q3_table5_moisture.csv")
    print(f"全部结果已保存到: {outdir.resolve()}")


if __name__ == "__main__":
    main()
