# -*- coding: utf-8 -*-
import pandas as pd, numpy as np
d=pd.read_csv("sens_grid/grid_theta1_theta3.csv")
p1=sorted(d.pct1.unique()); p3=sorted(d.pct3.unique())
print("行=θ3百分比, 列=θ1百分比")
print("       "+" ".join(f"{int(p*100):+6d}%" for p in p1))
for q in p3:
    cells=[]
    for p in p1:
        r=d[(abs(d.pct1-p)<1e-9)&(abs(d.pct3-q)<1e-9)].iloc[0]
        if r.reached==1: cells.append(f"{r.tdry_h:6.1f} ")
        elif r.Ce_eq>=0.15: cells.append("  B   ")   # 平衡含水>=0.15 永不达标
        else: cells.append("  S   ")                # 结壳/超时
    print(f"{int(q*100):+4d}%  "+" ".join(cells))
ok=d[d.reached==1]
print(f"\n达标 {len(ok)} 格; t范围 {ok.tdry_h.min():.2f}~{ok.tdry_h.max():.2f} h")
print("平衡不达标(Ce>=0.15):",(d.Ce_eq>=0.15).sum()," 结壳/超时:",((d.Ce_eq<0.15)&(d.reached==0)).sum())
print("\nθ1实际值:",[round(0.1272*(1+p),5) for p in p1])
print("θ3实际值:",[round(2.06175*(1+p),5) for p in p3])
