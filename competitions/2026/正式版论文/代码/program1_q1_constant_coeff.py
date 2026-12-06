# -*- coding: utf-8 -*-
"""
程序1：问题1——常系数热扩散 + 非线性水分扩散（圆柱径向一维）

模型
    rho*cp*dT/dt = (1/r) d/dr [ r*k*dT/dr ]
    dC/dt        = (1/r) d/dr [ r*D(C)*dC/dr ]
    D(C) = 7e-9 * exp(-0.89/C)

边界条件
    r=0: 对称边界，dT/dr=dC/dr=0
    r=R: 热流/水分流连续（Robin）
         k*dT/dr = h*(T_env - T_s)
         D*dC/dr = hm*(C_env - C_s)

数值方法
    保守有限体积法(FVM) + scipy.solve_ivp(BDF)
    半径网格采用 4001 个节点，并向积分器提供块三对角 Jacobian 稀疏模式。

输入
    附件1.xlsx：第1~3列依次为 时间/s、环境温度/°C、环境水分浓度/(kg/kg)

输出
    result1.xlsx：温度、水分浓度两个工作表，时间每1 s、半径取题目要求位置
    q1_full_fields_highres.npz：4001 节点完整温度、水分时空场
    q1_table1_temperature.csv / q1_table2_moisture.csv：论文表1/表2所需数据
    q1_temperature_heatmap.png / q1_moisture_heatmap.png
    q1_temperature_profiles.png / q1_moisture_profiles.png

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
from scipy.integrate import solve_ivp
from scipy.sparse import block_diag, diags

SCRIPT_DIR = Path(__file__).resolve().parent
YEAR_DIR = SCRIPT_DIR.parent
WORKSPACE_ROOT = YEAR_DIR.parents[1]
DEFAULT_ENV = WORKSPACE_ROOT / "题目" / "附件" / "附件1.xlsx"
DEFAULT_OUTDIR = YEAR_DIR / "result"

# =========================
# 1. 赛题参数（附录2）
# =========================
R = 0.02              # m, 半径2 cm
N_NODES = 4001        # 高分辨率生产网格
DR = R / (N_NODES - 1)
RHO = 820.0           # kg/m^3
CP = 2600.0           # J/(kg K)
K = 0.36              # W/(m K)
H = 25.0              # W/(m^2 K), 对流换热系数
HM = 8.0e-7           # m/s, 对流传质系数

T0 = 28.0             # °C, 药材初始温度
C0 = 2.55             # kg/kg, 药材初始干基含水率
T_END = 1800.0        # s

# High-accuracy production settings.  The componentwise absolute tolerances
# avoid applying a temperature-scaled tolerance to the much smaller moisture
# variable.
RTOL = 2.0e-10
ATOL_T = 1.0e-11
ATOL_C = 1.0e-12
MAX_STEP = 1.0

# 论文表1/2要求的时刻和位置
REPORT_TIMES = np.array([100, 300, 600, 900, 1200, 1500, 1800], dtype=float)
REPORT_R_CM = np.array([0.0, 0.5, 1.0, 1.5, 2.0], dtype=float)
OUTPUT_R_CM = np.linspace(0.0, 2.0, 21)


def load_environment(path: Path):
    """读取附件1，并构造线性插值的外界温度/水分浓度函数。"""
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
        # 区间内线性插值；超出附件1后保持最后测量值不变。
        Tq = np.interp(tq, t, Te, left=Te[0], right=Te[-1])
        Cq = np.interp(tq, t, Ce, left=Ce[0], right=Ce[-1])
        return float(Tq), float(Cq)

    return data, env


def harmonic_mean(a, b):
    """界面系数用调和平均，有利于严格保持界面通量连续。"""
    a = np.asarray(a)
    b = np.asarray(b)
    return 2.0 * a * b / np.maximum(a + b, 1e-300)


def build_grid(n_nodes: int = N_NODES):
    if n_nodes < 3:
        raise ValueError("径向节点数至少为3。")
    r = np.linspace(0.0, R, n_nodes)
    dr = R / (n_nodes - 1)
    # 节点控制体边界：中心处rm=0，表面处rp=R
    rm = np.maximum(r - 0.5 * dr, 0.0)
    rp = np.minimum(r + 0.5 * dr, R)
    # 圆柱单位轴向长度下，去掉公共2*pi后的控制体“体积”
    vol = 0.5 * (rp**2 - rm**2)
    return r, rm, rp, vol


def D_of_C(C):
    Csafe = np.maximum(C, 1e-8)
    return 7.0e-9 * np.exp(-0.89 / Csafe)


def make_rhs(env, r, rm, rp, vol):
    n = len(r)
    dr = float(r[1] - r[0])

    def rhs(t, y):
        T = y[:n]
        C = np.maximum(y[n:], 1e-8)
        Tenv, Cenv = env(t)

        # ---------- 热传导 ----------
        # gT = k*dT/dr。内部同一界面只计算一次，因此热流天然连续。
        gT = np.zeros(n + 1)
        gT[1:n] = K * (T[1:] - T[:-1]) / dr
        # 表面通量连续：k*dT/dr = h*(Tenv - Ts)
        gT[n] = H * (Tenv - T[-1])
        dTdt = (rp * gT[1:] - rm * gT[:-1]) / vol / (RHO * CP)

        # ---------- 水分扩散 ----------
        D = D_of_C(C)
        Dface = harmonic_mean(D[:-1], D[1:])
        gC = np.zeros(n + 1)
        gC[1:n] = Dface * (C[1:] - C[:-1]) / dr
        # 表面通量连续：D*dC/dr = hm*(Cenv - Cs)
        gC[n] = HM * (Cenv - C[-1])
        dCdt = (rp * gC[1:] - rm * gC[:-1]) / vol

        return np.concatenate([dTdt, dCdt])

    return rhs


def jacobian_sparsity(n: int):
    """两个径向场各自为三对角耦合，场间在问题一中不耦合。"""
    tri = diags(
        [np.ones(n - 1), np.ones(n), np.ones(n - 1)],
        offsets=[-1, 0, 1],
        shape=(n, n),
        format="csr",
    )
    return block_diag((tri, tri), format="csr")


def solve_q1(env, n_nodes: int = N_NODES, t_eval=None):
    r, rm, rp, vol = build_grid(n_nodes)
    n = len(r)
    y0 = np.concatenate([np.full(n, T0), np.full(n, C0)])
    if t_eval is None:
        t_eval = np.arange(0.0, T_END + 1.0, 1.0)

    atol = np.concatenate([np.full(n, ATOL_T), np.full(n, ATOL_C)])
    sol = solve_ivp(
        make_rhs(env, r, rm, rp, vol),
        (0.0, T_END),
        y0,
        method="BDF",
        t_eval=t_eval,
        rtol=RTOL,
        atol=atol,
        max_step=MAX_STEP,
        jac_sparsity=jacobian_sparsity(n),
    )
    if not sol.success:
        raise RuntimeError(sol.message)

    T = sol.y[:n, :].T
    C = sol.y[n:, :].T
    return r, sol.t, T, C, sol


def dataframe_for_excel(t, r, field):
    r_cm = r * 100.0
    sampled = np.vstack([np.interp(OUTPUT_R_CM, r_cm, row) for row in field])
    columns = ["时间/s"] + [f"{x:g} cm" for x in OUTPUT_R_CM]
    arr = np.column_stack([t, sampled])
    out = pd.DataFrame(arr, columns=columns)
    out["时间/s"] = out["时间/s"].round(0).astype(int)
    for col in columns[1:]:
        out[col] = out[col].round(4)
    return out


def extract_report(t, r, field, report_times, report_r_cm):
    r_cm = r * 100.0
    rows = []
    for tt in report_times:
        it = int(np.argmin(np.abs(t - tt)))
        vals = np.interp(report_r_cm, r_cm, field[it, :])
        rows.append([tt] + list(vals))
    cols = ["时间/s"] + [f"{x:g} cm" for x in report_r_cm]
    df = pd.DataFrame(rows, columns=cols)
    return df.round(4)


def save_plots(outdir: Path, t, r, T, C):
    r_cm = r * 100.0

    # 温度时空图
    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(T, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], t[0], t[-1]])
    ax.set_xlabel("Radius r / cm")
    ax.set_ylabel("Time / s")
    ax.set_title("Q1 Temperature T(r,t) / °C")
    fig.colorbar(im, ax=ax, label="Temperature / °C")
    fig.tight_layout()
    fig.savefig(outdir / "q1_temperature_heatmap.png", dpi=180)
    plt.close(fig)

    # 水分时空图
    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(C, origin="lower", aspect="auto",
                   extent=[r_cm[0], r_cm[-1], t[0], t[-1]])
    ax.set_xlabel("Radius r / cm")
    ax.set_ylabel("Time / s")
    ax.set_title("Q1 Moisture C(r,t) / (kg/kg)")
    fig.colorbar(im, ax=ax, label="Moisture / (kg/kg)")
    fig.tight_layout()
    fig.savefig(outdir / "q1_moisture_heatmap.png", dpi=180)
    plt.close(fig)

    # 论文指定时刻的径向剖面
    fig, ax = plt.subplots(figsize=(8, 5))
    for tt in REPORT_TIMES:
        it = int(np.argmin(np.abs(t - tt)))
        ax.plot(r_cm, T[it], label=f"{int(tt)} s")
    ax.set_xlabel("Radius r / cm")
    ax.set_ylabel("Temperature / °C")
    ax.set_title("Q1 Radial temperature profiles")
    ax.grid(alpha=0.25)
    ax.legend(ncol=2, fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "q1_temperature_profiles.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    for tt in REPORT_TIMES:
        it = int(np.argmin(np.abs(t - tt)))
        ax.plot(r_cm, C[it], label=f"{int(tt)} s")
    ax.set_xlabel("Radius r / cm")
    ax.set_ylabel("Moisture / (kg/kg)")
    ax.set_title("Q1 Radial moisture profiles")
    ax.grid(alpha=0.25)
    ax.legend(ncol=2, fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "q1_moisture_profiles.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", default=DEFAULT_ENV, help="附件1.xlsx路径")
    parser.add_argument("--outdir", default=DEFAULT_OUTDIR, help="输出文件夹")
    parser.add_argument("--nodes", type=int, default=N_NODES, help="径向节点数")
    args = parser.parse_args()

    env_path = Path(args.env)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    env_df, env = load_environment(env_path)
    import time
    started = time.perf_counter()
    r, t, T, C, sol = solve_q1(env, n_nodes=args.nodes)
    elapsed = time.perf_counter() - started

    # result1.xlsx
    temp_df = dataframe_for_excel(t, r, T)
    moist_df = dataframe_for_excel(t, r, C)
    with pd.ExcelWriter(outdir / "result1.xlsx", engine="openpyxl") as writer:
        temp_df.to_excel(writer, sheet_name="温度", index=False)
        moist_df.to_excel(writer, sheet_name="水分浓度", index=False)
        pd.DataFrame({
            "参数": ["径向节点数", "空间步长/m", "时间输出间隔/s", "工作簿径向间隔/cm", "完整场文件"],
            "数值": [args.nodes, R / (args.nodes - 1), 1.0, 0.1, "q1_full_fields_highres.npz"],
        }).to_excel(writer, sheet_name="计算信息", index=False)

    np.savez_compressed(
        outdir / "q1_full_fields_highres.npz",
        time_s=t,
        radius_m=r,
        temperature_C=T,
        moisture_kgkg=C,
    )

    # 论文表1、表2
    table1 = extract_report(t, r, T, REPORT_TIMES, REPORT_R_CM)
    table2 = extract_report(t, r, C, REPORT_TIMES, REPORT_R_CM)
    table1.to_csv(outdir / "q1_table1_temperature.csv", index=False, encoding="utf-8-sig")
    table2.to_csv(outdir / "q1_table2_moisture.csv", index=False, encoding="utf-8-sig")

    save_plots(outdir, t, r, T, C)

    summary = {
        "status": "completed",
        "question": "Q1",
        "method": "BDF",
        "rtol": RTOL,
        "atol_temperature": ATOL_T,
        "atol_moisture": ATOL_C,
        "max_step_s": MAX_STEP,
        "n_nodes": int(args.nodes),
        "dr_m": float(R / (args.nodes - 1)),
        "nfev": int(sol.nfev),
        "njev": int(sol.njev),
        "nlu": int(sol.nlu),
        "wall_time_s": elapsed,
        "terminal_center_temperature_C": float(T[-1, 0]),
        "terminal_surface_temperature_C": float(T[-1, -1]),
        "terminal_center_moisture": float(C[-1, 0]),
        "terminal_surface_moisture": float(C[-1, -1]),
    }
    (outdir / "q1_bdf_run_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n=== 表1：30分钟内药材温度 / °C ===")
    print(table1.to_string(index=False))
    print("\n=== 表2：30分钟内药材水分浓度 / (kg/kg) ===")
    print(table2.to_string(index=False))
    print(f"\n结果已保存到: {outdir.resolve()}")


if __name__ == "__main__":
    main()
