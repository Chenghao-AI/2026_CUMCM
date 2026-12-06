# -*- coding: utf-8 -*-
"""诊断水活度边界：平衡含水率、长时间渐近、与Robin初始通量对比、参数敏感性"""
import importlib.util, sys, numpy as np
from pathlib import Path
from scipy.optimize import brentq
from scipy.integrate import solve_ivp

spec = importlib.util.spec_from_file_location(
    "wa", r"C:\Users\24307\Desktop\a题\alternative\program2_q2_q3_water_activity_boundary_v2(1).py")
wa = importlib.util.module_from_spec(spec); sys.modules["wa"]=wa; spec.loader.exec_module(wa)

# ---- 1. 尾段环境状态 ----
Tinf_c, w = 50.165, 0.04986
rv_inf, RH, pv = wa.ambient_vapor_state(w, Tinf_c)
psat = wa.saturation_vapor_pressure(Tinf_c)
print(f"尾段 T={Tinf_c} C, w={w}")
print(f"  p_v={pv:.1f} Pa, p_sat={psat:.1f} Pa, RH_inf={RH:.4f}, rho_v_inf={rv_inf:.5f} kg/m3")

# ---- 2. 平衡含水率 Ce: a_w(Ce,T)=RH_inf ----
p = wa.BoundaryParams()
def f(C): return wa.water_activity_halsey(np.array([C]), np.array([Tinf_c]), p)[0]-RH
Ce = brentq(f, 1e-3, 2.5)
print(f"  >> 占位Halsey(A={p.A},B={p.B},n={p.n}) 平衡含水率 Ce={Ce:.5f} kg/kg  (阈值0.15, Ce>0.15 => 永不达标)")

# 扫等温线参数：要 Ce<=0.15 需要多强？固定 B,n 扫 A；固定 A,n 扫 n
print("\n  参数敏感性(尾段平衡含水率 Ce):")
for A in [-2.72,-3.0,-3.5,-4.0,-5.0]:
    pp=wa.BoundaryParams(A=A); CeA=brentq(lambda C: wa.water_activity_halsey(np.array([C]),np.array([Tinf_c]),pp)[0]-RH,1e-3,2.5)
    print(f"    A={A:5.2f} (B={pp.B},n={pp.n}): Ce={CeA:.4f}  {'达标' if CeA<0.15 else '不达标'}")
for n in [1.37,1.6,2.0,2.5,3.0]:
    pp=wa.BoundaryParams(n=n); Cen=brentq(lambda C: wa.water_activity_halsey(np.array([C]),np.array([Tinf_c]),pp)[0]-RH,1e-3,2.5)
    print(f"    n={n:4.2f} (A={pp.A},B={pp.B}): Ce={Cen:.4f}  {'达标' if Cen<0.15 else '不达标'}")

# ---- 3. 长时间积分确认渐近 ----
_, env = wa.load_environment(Path(r"C:\Users\24307\Desktop\a题\input\附件\附件1.xlsx"))
r,rm,rp,vol = wa.build_grid(); ng=len(r)
rhs = wa.make_rhs(env,r,rm,rp,vol,p)
def ev(t,y): return np.max(y[ng:])-0.15
ev.terminal=True; ev.direction=-1
sol=solve_ivp(rhs,(0,120*86400),wa.initial_state(ng),method="BDF",events=ev,
              dense_output=False,rtol=1e-6,atol=1e-9,max_step=1800)
print(f"\n120天积分: 终点t={sol.t[-1]/86400:.2f}d, maxC={np.max(sol.y[ng:,-1]):.5f}, 触发事件={len(sol.t_events[0])>0}")

# ---- 4. 初始蒸发通量：水活度 vs 题给Robin ----
J_wa,aw,_,hm_air,rvs,rvi = wa.evaporation_flux(2.55,28.0,28.0,0.01963,p)
# 题给Robin: 质量通量 = rho_d * hm*(Cs-Cinf), rho_d守恒=rho(C0)/(1+C0)
rho0=650+128*2.55; rhod_cons=rho0/(1+2.55)
J_robin_cons = rhod_cons*8e-7*(2.55-0.01963)
J_robin_650  = 650*8e-7*(2.55-0.01963)
print(f"\n初始(t=0)表面向外质量通量:")
print(f"  水活度路线: J={J_wa:.3e} kg/m2s (Lewis hm_air={hm_air:.4f} m/s, aw={aw:.3f}, RH=0.8198)")
print(f"  题给Robin(守恒rho_d={rhod_cons:.1f}): J={J_robin_cons:.3e}")
print(f"  题给Robin(若误用rho_d=650): J={J_robin_650:.3e}")
print(f"  比值 Robin守恒/水活度 = {J_robin_cons/J_wa:.2f}x")
