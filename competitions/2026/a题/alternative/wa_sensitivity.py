# -*- coding: utf-8 -*-
"""阶段5：主模型 Modified-Halsey 不确定性/稳健性扫描（N=801）。"""
import json
import numpy as np, pandas as pd
import wa_core as W

N=801
MAIN=dict(n=1.5,Ce=0.092)
s_main,RH=W.scale_from_Ce("mod_halsey",0.092,1.5,0.0)
THETA_MAIN=dict(s=s_main,n=1.5,t2=0.0)
rows=[]
print("== 平衡含水率 Ce（重标定尺度，物理选型）==")
for ce in [0.085,0.088,0.092,0.095,0.100]:
    r=W.integrate("mod_halsey",1.5,ce,N=N,end_days=4,rtol=1e-9,atol_T=1e-9,atol_C=1e-11,max_step_s=180)
    rows.append(dict(group="Ce",tag=f"Ce={ce}",t_dry_h=r["t_dry_h"])); print(f"Ce         Ce={ce}            t_dry={r['t_dry_h']:.4f}")

print("== Lewis 数 ==")
for le in [0.8,0.9,1.0]:
    r=W.integrate("mod_halsey",1.5,0.092,N=N,le=le,end_days=4,rtol=1e-9,atol_T=1e-9,atol_C=1e-11,max_step_s=180)
    rows.append(dict(group="Le",tag=f"Le={le}",t_dry_h=r["t_dry_h"])); print(f"Le         Le={le}            t_dry={r['t_dry_h']:.4f}")

print("== 环境尾湿 w（固定材料等温线，w±0.01）==")
for ww in [0.03986,0.04986,0.05986]:
    r=W.integrate("mod_halsey",1.5,0.092,N=N,tail_w=ww,theta_override=THETA_MAIN,end_days=4,
                  rtol=1e-9,atol_T=1e-9,atol_C=1e-11,max_step_s=180)
    rows.append(dict(group="tail_w",tag=f"w={ww}",t_dry_h=r["t_dry_h"])); print(f"tail_w     w={ww}         t_dry={r['t_dry_h']}")

print("== 表面加密 beta（数值，N=801）==")
for b in [2.0,2.5,3.0]:
    r=W.integrate("mod_halsey",1.5,0.092,N=N,beta=b,end_days=4,rtol=1e-9,atol_T=1e-9,atol_C=1e-11,max_step_s=180)
    rows.append(dict(group="beta",tag=f"beta={b}",t_dry_h=r["t_dry_h"])); print(f"beta       beta={b}          t_dry={r['t_dry_h']:.4f}")

print("== 温度系数 t2（保持50C等效重标定）==")
for t2 in [-0.01,0.0,0.01]:
    s,_=W.scale_from_Ce("mod_halsey",0.092,1.5,t2)
    r=W.integrate("mod_halsey",1.5,0.092,N=N,t2=t2,end_days=4,rtol=1e-9,atol_T=1e-9,atol_C=1e-11,max_step_s=180)
    rows.append(dict(group="t2",tag=f"t2={t2}",t_dry_h=r["t_dry_h"])); print(f"t2         t2={t2}          t_dry={r['t_dry_h']:.4f}")

df=pd.DataFrame(rows); df.to_csv("fidelity/sensitivity.csv",index=False,encoding="utf-8-sig")
print("\nsaved fidelity/sensitivity.csv")
