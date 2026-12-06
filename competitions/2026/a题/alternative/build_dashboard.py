# -*- coding: utf-8 -*-
"""汇总水活度路线全部标定结果，生成自包含 ECharts 仪表盘 HTML。"""
import json, glob
import numpy as np, pandas as pd
import wa_core as W

fid={m:json.load(open(f"fidelity/fid_{m}.json",encoding="utf-8")) for m in W.MODELS}
hist=pd.read_csv("fidelity/hist_mod_halsey.csv")
sens=pd.read_csv("fidelity/sensitivity.csv")

# 1) 烘干曲线（maxC/surfC, 温度）
hc=hist.t_h.round(2).tolist()
maxC=hist.maxC.round(4).tolist(); surfC=hist.surfC.round(4).tolist()
cT=hist.centerT.round(3).tolist(); sT=hist.surfT.round(3).tolist()
td_main=fid["mod_halsey"]["grids"]["1601"]["t_dry_h"]

# 2) 六模型 t_dry
mdl_cn=[W.MODEL_CN[m] for m in W.MODELS]
td1601=[round(fid[m]["grids"]["1601"]["t_dry_h"],3) for m in W.MODELS]
td801=[round(fid[m]["grids"]["801"]["t_dry_h"],3) for m in W.MODELS]
orders=[round(fid[m]["richardson_order"],3) for m in W.MODELS]

# 3) 六模型标定等温线 aw(C)@50.165
Cs=np.linspace(0.05,0.5,120)
iso={}
for m in W.MODELS:
    th=fid[m]["grids"]["1601"]["theta"]
    iso[W.MODEL_CN[m]]=[round(float(x),4) for x in W.water_activity(m,Cs,W.TAIL_T_C,th)]
iso_x=[round(float(x),3) for x in Cs]

# 4) U型 t_dry(Ce) 扫描（每模型按Ce中位）
u={}
for m in W.MODELS:
    d=pd.read_csv(f"scan/scan_{m}.csv"); d=d[d.ok==1]
    g=d.groupby("Ce").t_dry_h.median()
    u[W.MODEL_CN[m]]=[round(float(v),2) for v in g.values]
u_x=[round(float(v),3) for v in g.index]

# 5) 敏感性 tornado（相对 N=801 基准 68.5989）
base=68.5989
def pair(group):
    d=sens[sens.group==group]
    return [(round(base-float(d.t_dry_h.iloc[0]),2),round(float(d.t_dry_h.iloc[-1])-base,2))]
tor={}
for g,lab in [("tail_w","环境尾湿 w±0.01"),("Ce","平衡含水 Ce 0.085-0.10"),
              ("模型族","六等温线模型"),("Le","Lewis 数 0.8-1.0"),
              ("t2","温度系数 t2±0.01"),("beta","表面加密 β 2-3")]:
    if g=="模型族": tor[lab]=(round(base-min(td1601),2),round(max(td1601)-base,2))
    else:
        d=sens[sens.group==g]; v=d.t_dry_h.values
        tor[lab]=(round(base-float(v.min()),2),round(float(v.max())-base,2))

DATA=dict(hc=hc,maxC=maxC,surfC=surfC,cT=cT,sT=sT,td=round(td_main,3),
          mdl=mdl_cn,td1601=td1601,td801=td801,orders=orders,
          iso_x=iso_x,iso=iso,u_x=u_x,u=u,tor=tor)
json.dump(DATA,open("fidelity/_dash_data.json","w",encoding="utf-8"),ensure_ascii=False)
print("data ready; td_main=",DATA["td"],"models",list(zip(DATA['mdl'],DATA['td1601'])))
print("tornado",tor)
