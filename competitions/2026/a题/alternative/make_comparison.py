# -*- coding: utf-8 -*-
import json
import numpy as np, pandas as pd
import wa_core as W
LIT={"oswin":"Oswin：II型，部分药材(大黄等)最佳",
 "henderson":"Henderson：常用，残差常呈系统性",
 "mod_henderson":"Mod.Henderson：藏红花等可接受",
 "mod_halsey":"★Mod.Halsey：药用/芳香植物解吸最常最佳、残差随机(迷迭香R²=0.99)",
 "mod_chungpfost":"Mod.Chung-Pfost：谷物常用，药材次之",
 "mod_oswin":"Mod.Oswin：药材次优(芳香植物综述/藏红花)"}
rows=[]
for m in W.MODELS:
    r=json.load(open(f"fidelity/fid_{m}.json",encoding="utf-8"))
    g=r["grids"]["1601"]; q=r["q2_3h"]
    rows.append(dict(模型=W.MODEL_CN[m],形状n=r["n"],平衡Ce=r["Ce"],
        尺度s=round(g["theta"]["s"],6),
        Q3烘干_h=round(g["t_dry_h"],4),天=round(g["t_dry_h"]/24,4),
        Richardson阶=round(r["richardson_order"],3),
        T3h_中心=round(q["T"][0],4),T3h_表面=round(q["T"][-1],4),
        C3h_中心=round(q["C"][0],4),C3h_表面=round(q["C"][-1],4),
        文献适用性=LIT[m]))
df=pd.DataFrame(rows)
df.to_csv("output_wa/model_comparison.csv",index=False,encoding="utf-8-sig")
td=df["Q3烘干_h"]
print(df.drop(columns="文献适用性").to_string(index=False))
print(f"\n六模型: 均值={td.mean():.3f}h  极差={td.max()-td.min():.3f}h  区间[{td.min():.3f},{td.max():.3f}]h = [{td.min()/24:.3f},{td.max()/24:.3f}]天")
print("扩散下限(hm→∞)=66.73h; 主模型 Mod.Halsey=",float(td[df.模型=='Modified Halsey'].iloc[0]),"h")
