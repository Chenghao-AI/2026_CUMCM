# -*- coding: utf-8 -*-
"""
生产级"水活度-对流蒸发"径向热湿耦合求解器（CUMCM-2026 A，Q2/Q3）。

与 alternative/program2_..._v2 的物理模型一致，但做了生产级加固：
  * 表面加密非均匀网格（sinh 拉伸），FVM 在任意非均匀网格严格守恒；
  * 干物质表观密度用固定域守恒值 rho_d = rho(C0)/(1+C0)，而非 C=0 极限；
  * 环境用 PCHIP 保形插值、尾值保持（与主 Robin 模型同一环境输入）；
  * 六种等温线统一为 a_w(C, T_C; theta)，尺度参数可由"目标平衡含水率"
    穿过 (Ce, RH_inf) 解析反解，只保留形状参数为自由旋钮（可辨识、确定性）；
  * 稀疏 BDF、严格容差、连续首次过阈事件、dense_output。

状态向量 y = [T_0..T_{N-1}(degC), C_0..C_{N-1}(干基 kg/kg)]。
向外（r 增大）为正方向。
"""
from __future__ import annotations
import math
import numpy as np
from pathlib import Path
from scipy.integrate import solve_ivp
from scipy.interpolate import PchipInterpolator
from scipy.sparse import lil_matrix

# ----------------------- 物理常数 -----------------------
R_M = 0.02                 # 圆柱半径 m（Q2/Q3 固定域）
T0_C = 28.0
C0 = 2.55
H_HEAT = 25.0             # W/(m2 K) 题给对流换热系数
R_V = 461.5               # 水蒸气 J/(kg K)
R_DA = 287.05             # 干空气 J/(kg K)
P_ATM = 101325.0
CP_AIR = 1006.0
LE_AIR = 0.90
EPS_W = R_DA / R_V
TAIL_T_C = 50.165         # 附件1 尾值（>14400s 保持）
TAIL_W = 0.04986
ENV_LAST_S = 14400.0

MODELS = ["oswin", "henderson", "mod_henderson", "mod_halsey",
          "mod_chungpfost", "mod_oswin"]
MODEL_CN = {
    "oswin": "Oswin", "henderson": "Henderson", "mod_henderson": "Modified Henderson",
    "mod_halsey": "Modified Halsey", "mod_chungpfost": "Modified Chung-Pfost",
    "mod_oswin": "Modified Oswin"}

# ----------------------- 环境（与主模型同源） -----------------------
def load_environment(csv_path: Path):
    d = np.genfromtxt(csv_path, delimiter=",", names=True, encoding="utf-8-sig")
    t = d["time_s"].astype(float)
    Te = d["temperature_c"].astype(float)
    w = d["ambient_moisture_kg_kg"].astype(float)
    fT = PchipInterpolator(t, Te, extrapolate=False)
    fw = PchipInterpolator(t, w, extrapolate=False)
    def env(tt):
        if tt >= t[-1]:
            return TAIL_T_C, TAIL_W
        if tt <= t[0]:
            return float(Te[0]), float(w[0])
        return float(fT(tt)), float(fw(tt))
    return env

# ----------------------- 热力学辅助 -----------------------
def p_sat_pa(T_c):
    T_c = np.asarray(T_c, dtype=float)
    return 611.21 * np.exp((18.678 - T_c / 234.5) * (T_c / (257.14 + T_c)))

def lv_jkg(T_c):
    return np.maximum((2.501 - 0.002361 * np.asarray(T_c, dtype=float)) * 1e6, 1.0e6)

def ambient_from_w(w, T_c):
    """含湿比 w(kg水/kg干空气) -> (rho_v kg/m3, RH, p_v Pa)。"""
    Tk = max(T_c + 273.15, 1.0)
    w = max(w, 0.0)
    pv = P_ATM * w / max(EPS_W + w, 1e-30)
    ps = float(p_sat_pa(T_c))
    rh = pv / max(ps, 1e-30)
    rv = pv / (R_V * Tk)
    return float(rv), float(rh), float(pv)

def hm_lewis(Ts_c, Tinf_c, le=LE_AIR):
    Tfilm = 0.5 * (Ts_c + Tinf_c) + 273.15
    rho_air = P_ATM / (R_DA * max(Tfilm, 1.0))
    return H_HEAT / (rho_air * CP_AIR) * le ** (-2.0 / 3.0)

# ----------------------- 附录3 物性 -----------------------
def properties(C, T_c):
    Cs = np.maximum(C, 1e-8)
    Tk = np.maximum(T_c + 273.15, 1.0)
    rho = 650.0 + 128.0 * Cs
    cp = 1450.0 + 2736.0 * Cs / (Cs + 1.0)
    k = 0.21 + 0.38 * Cs / (Cs + 1.0)
    D = 2.4e-3 * np.exp(-0.45 / Cs) * np.exp(-3850.0 / Tk)
    return rho, cp, k, D

RHO_D = (650.0 + 128.0 * C0) / (1.0 + C0)   # 固定域守恒干物质表观密度 ≈275.05

# ----------------------- 六种等温线 a_w(C,Tc;theta) -----------------------
def water_activity(model, C, T_c, theta):
    """返回 a_w，向量化 C。theta=dict，尺度字段 s、形状 n、温度系数 t2。
    统一约定：温度相关项在主标定折叠为 50C 等效（t2=0），尺度 s 已由 Ce 反解。"""
    X = np.maximum(np.asarray(C, dtype=float), 1e-7)
    tc = float(np.asarray(T_c, dtype=float))
    s, n, t2 = theta["s"], theta["n"], theta.get("t2", 0.0)
    if model == "oswin":           # 无温度项：s=theta1, n=1/theta2
        z = (X / s) ** (1.0 / n)
        aw = z / (1.0 + z)
    elif model == "henderson":     # s=theta1, n=theta2
        aw = 1.0 - np.exp(-s * X ** n)
    elif model == "mod_henderson": # s*(tc+t2) 为组合尺度, n=t3
        aw = 1.0 - np.exp(-s * (tc + t2) * X ** n)
    elif model == "mod_halsey":    # exp((ln s + t2*tc))/X^n 组合, n=t3
        K = s * np.exp(t2 * tc)
        aw = np.exp(-K / np.power(X, n))
    elif model == "mod_chungpfost":# s/(tc+t2)*exp(-n*C), n=t3
        aw = np.exp(-(s / (tc + t2)) * np.exp(-n * X))
    elif model == "mod_oswin":     # (s+t2*tc)/C 组合, n=t3
        K = s + t2 * tc
        aw = 1.0 / (1.0 + (K / X) ** n)
    else:
        raise ValueError(model)
    return np.clip(aw, 1e-7, 1 - 1e-7)

# ---- 由"目标平衡含水率 Ce（在 50.165C, RH=RH_tail）"反解尺度 s ----
def scale_from_Ce(model, Ce, n, t2=0.0, T_star_c=TAIL_T_C):
    w = TAIL_W
    _, RH, _ = ambient_from_w(w, T_star_c)
    if model == "oswin":
        s = Ce / (RH / (1 - RH)) ** n
    elif model == "henderson":
        s = -math.log(1 - RH) / Ce ** n
    elif model == "mod_henderson":
        K = -math.log(1 - RH) / Ce ** n       # K = s*(T*+t2)
        s = K / (T_star_c + t2)
    elif model == "mod_halsey":
        K = -math.log(RH) * Ce ** n           # K = s*exp(t2 T*)
        s = K / math.exp(t2 * T_star_c)
    elif model == "mod_chungpfost":
        K = -math.log(RH) * math.exp(n * Ce)  # K = s/(T*+t2)
        s = K * (T_star_c + t2)
    elif model == "mod_oswin":
        K = Ce * (1.0 / RH - 1.0) ** (1.0 / n)  # K = s+t2 T*
        s = K - t2 * T_star_c
    else:
        raise ValueError(model)
    return s, RH

def equilibrium_Ce(model, theta, T_c=TAIL_T_C, rh=None):
    """数值反解 a_w(Ce)=RH（校验用）。"""
    from scipy.optimize import brentq
    if rh is None:
        _, rh, _ = ambient_from_w(TAIL_W, T_c)
    return brentq(lambda C: water_activity(model, np.array([C]), T_c, theta)[0] - rh,
                  1e-4, 2.5, xtol=1e-9)

# ----------------------- 表面加密非均匀网格 -----------------------
def stretched_grid(N, beta=2.5):
    """返回节点 r(m)、面 rf(m-1长度N)、控制体体积权重 V、面间距 drf。"""
    s = np.linspace(0.0, 1.0, N)
    g = np.sinh(beta * s) / math.sinh(beta)     # 0->1，表面加密
    r = R_M * g
    rf = 0.5 * (r[:-1] + r[1:])                 # 内部面 N-1 个
    # 控制体边界：轴体面=0；内部相邻面中点；表面外边界=R
    rb = np.empty(N + 1); rb[0] = 0.0
    rb[1:N] = rf; rb[N] = R_M
    V = 0.5 * (rb[1:] ** 2 - rb[:-1] ** 2)      # 去掉 pi*L
    drf = np.diff(r)
    return r, rf, V, drf, rb

def _harm(a, b):
    return 2.0 * a * b / np.maximum(a + b, 1e-300)

# ----------------------- 一次完整积分 -----------------------
def integrate(model, shape_n, Ce_target, N=161, beta=2.5, end_days=6.0,
              rtol=1e-9, atol_T=1e-8, atol_C=1e-10, max_step_s=300.0,
              le=LE_AIR, t2=0.0, tail_w=None, return_sol=False, verbose=False,
              theta_override=None, rec_times=None, hm_mult=1.0):
    env = load_environment(Path(__file__).parent.parent / "data" / "processed" / "environment.csv")
    r, rf, V, drf, rb = stretched_grid(N, beta)
    Nm1 = N - 1
    s_scale, RH_star = scale_from_Ce(model, Ce_target, shape_n, t2)
    theta = {"s": s_scale, "n": shape_n, "t2": t2}
    global TAIL_W
    orig_tail = TAIL_W
    if tail_w is not None:
        TAIL_W = tail_w; s_scale, RH_star = scale_from_Ce(model, Ce_target, shape_n, t2); theta["s"]=s_scale
    if theta_override is not None:
        theta = dict(theta_override); _, RH_star = scale_from_Ce(model, Ce_target, shape_n, t2)

    def rhs(t, y):
        T = y[:N]; C = np.maximum(y[N:], 1e-9)
        Tinf, w = env(t)
        rho, cp, k, D = properties(C, T)
        # 表面蒸发
        aw_s = float(water_activity(model, C[Nm1:Nm1+1], T[Nm1], theta)[0])
        rvs = aw_s * float(p_sat_pa(T[Nm1])) / (R_V * max(T[Nm1] + 273.15, 1.0))
        rvi, _, _ = ambient_from_w(w, Tinf)
        hm = hm_lewis(T[Nm1], Tinf, le) * hm_mult
        J = hm * (rvs - rvi)                        # kg/(m2 s)，向外正
        # 系数面调和
        kf = _harm(k[:-1], k[1:]); Df = _harm(D[:-1], D[1:])
        # 热通量 gT = k dT/dr
        gT = np.zeros(N + 1)
        gT[1:N] = kf * np.diff(T) / drf
        gT[N] = H_HEAT * (Tinf - T[Nm1]) - float(lv_jkg(T[Nm1])) * J
        dT = (rb[1:] * gT[1:] - rb[:-1] * gT[:-1]) / V / (rho * cp)
        # 水分通量 gC = D dC/dr（固定域，干基，表面 = -J/rho_d）
        gC = np.zeros(N + 1)
        gC[1:N] = Df * np.diff(C) / drf
        gC[N] = -J / RHO_D
        dC = (rb[1:] * gC[1:] - rb[:-1] * gC[:-1]) / V
        return np.concatenate([dT, dC])

    def event(t, y):
        return float(np.max(y[N:]) - 0.15)
    event.terminal = True; event.direction = -1.0

    # 稀疏结构（块三对角 + 热-湿互相依赖）
    sp = lil_matrix((2 * N, 2 * N), dtype=int)
    for i in range(N):
        for j in range(max(0, i - 1), min(N, i + 2)):
            sp[i, j] = 1; sp[i, N + j] = 1; sp[N + i, j] = 1; sp[N + i, N + j] = 1
    y0 = np.concatenate([np.full(N, T0_C), np.full(N, C0)])
    t_eval = np.atleast_1d(rec_times).astype(float) if rec_times is not None else None
    sol = solve_ivp(rhs, (0.0, end_days * 86400.0), y0, method="BDF",
                    rtol=rtol, atol=np.r_[np.full(N, atol_T), np.full(N, atol_C)],
                    events=event, dense_output=return_sol, max_step=max_step_s,
                    jac_sparsity=sp.tocsr(), t_eval=t_eval)
    TAIL_W = orig_tail
    if not sol.success:
        return {"ok": False, "message": sol.message, "model": model, "theta": theta, "RH_star": RH_star}
    td = float(sol.t_events[0][0]) if len(sol.t_events[0]) else None
    out = {"ok": True, "model": model, "theta": theta, "RH_star": RH_star,
           "t_dry_s": td, "t_dry_h": td / 3600 if td else None,
           "reached": td is not None, "grid": (r,), "nfe": sol.nfev}
    if rec_times is not None and sol.y.shape[1] > 0:
        Y = sol.y
        rec = []
        for j in range(Y.shape[1]):
            Tj, Cj = Y[:N, j], Y[N:, j]
            rec.append((float(Tj[0]), float(Tj[-1]), float(Cj[0]), float(Cj[-1])))
        out["rec"] = rec  # (Tc, Ts, centerC, surfC) per rec_time
    if return_sol:
        out["sol"] = sol; out["r"] = r
    return out

def sample_fields(sol, r, times_s):
    Y = sol.sol(np.atleast_1d(times_s).astype(float))
    N = len(r)
    return Y[:N].T, Y[N:].T
