# -*- coding: utf-8 -*-
"""用水活度主模型(Modified Halsey, Ce=0.092,n=1.5)高保真解生成 result2/result3 与论文表3/4/5。
result2: 0..10800s 每1s × 距离0..2cm每0.1cm(21列)，温度/水分两 sheet。
result3: 0..td 每60s(+精确达标行) × 21列，Sheet1。"""
import time as _t
import numpy as np, pandas as pd
import openpyxl
from pathlib import Path
import wa_core as W

MODEL="mod_halsey"; N_USE=1601; BETA=2.5
N_N,CE_N=1.5,0.092
DIST_CM=np.round(np.arange(0,2.0001,0.1),2)          # 0..2 cm, 21
DIST_M=DIST_CM/100.0
TPL=Path("../input/附件/附件3")
OUT=Path("output_wa"); OUT.mkdir(exist_ok=True)

print("高保真积分主模型 N=",N_USE)
t0=_t.time()
r=W.integrate(MODEL,N_N,CE_N,N=N_USE,beta=BETA,end_days=4,rtol=1e-9,
              atol_T=1e-9,atol_C=1e-11,max_step_s=180,return_sol=True)
sol=r["sol"]; rr=r["r"]; NN=len(rr); td_s=r["t_dry_s"]
print(f"  t_dry={r['t_dry_h']:.4f}h = {td_s:.2f}s,  wall {_t.time()-t0:.1f}s")

def fields_at(times):
    """返回 T,C: (nt,21) 在标准距离点，分块调用 dense output。"""
    times=np.asarray(times,float); T_out=np.empty((len(times),len(DIST_M))); C_out=T_out.copy()
    blk=800
    for i in range(0,len(times),blk):
        sl=slice(i,min(i+blk,len(times)))
        Y=sol.sol(times[sl])                                  # (2N, nt)
        Tt,Ct=Y[:NN],Y[NN:]
        for j in range(Y.shape[1]):
            T_out[i+j]=np.interp(DIST_M,rr,Tt[:,j])
            C_out[i+j]=np.interp(DIST_M,rr,np.maximum(Ct[:,j],0))
    return T_out,C_out

def style_sheet(ws,ncol):
    ws.cell(1,1,"时间\\到药材中心的距离")
    for j,d in enumerate(DIST_CM): ws.cell(1,2+j,float(d))

# ---------- result2 ----------
print("生成 result2 (每秒×21列)...")
t2=np.arange(0,10800+1,1.0)
T2,C2=fields_at(t2)
wb=openpyxl.load_workbook(TPL/"result2.xlsx")
for ws in wb.worksheets: ws.delete_rows(2,ws.max_row)  # 清示意行
wsT=wb["温度"]; wsC=wb["水分浓度"]
style_sheet(wsT,21); style_sheet(wsC,21)
for i,tt in enumerate(t2):
    wsT.cell(i+2,1,int(tt)); wsC.cell(i+2,1,int(tt))
    for j in range(21):
        cT=wsT.cell(i+2,2+j,round(float(T2[i,j]),4)); cT.number_format="0.0000"
        cC=wsC.cell(i+2,2+j,round(float(C2[i,j]),4)); cC.number_format="0.0000"
wb.save(OUT/"result2_wa.xlsx"); print("  saved result2_wa.xlsx",T2.shape)

# ---------- result3 ----------
print("生成 result3 (每60s×21列)...")
t3=np.arange(0,td_s,60.0); t3=np.append(t3,td_s)
T3,C3=fields_at(t3)
wb3=openpyxl.load_workbook(TPL/"result3.xlsx")
ws=wb3.worksheets[0]; ws.delete_rows(2,ws.max_row)
style_sheet(ws,21); ws.title="水分浓度"
for i,tt in enumerate(t3):
    ws.cell(i+2,1,round(float(tt),2))
    for j in range(21):
        cc=ws.cell(i+2,2+j,round(float(C3[i,j]),4)); cc.number_format="0.0000"
wb3.save(OUT/"result3_wa.xlsx"); print("  saved result3_wa.xlsx",C3.shape)

# ---------- 论文表3/4：每0.5h，距离0/0.5/1/1.5/2 ----------
th=np.arange(0,3.0001,0.5)*3600
Tt,Ct=fields_at(th)
sel=[0,5,10,15,20]
tab34=pd.DataFrame({"t_h":(th/3600)})
for k,name in [(Tt,"T"),(Ct,"C")]:
    for jj,d in zip(sel,[0,0.5,1,1.5,2]):
        tab34[f"{name}_{d}cm"]=np.round(k[:,jj],4)
tab34.to_csv(OUT/"paper_table34.csv",index=False,encoding="utf-8-sig")
# ---------- 论文表5：每6h，距离0.5cm间隔 ----------
t5h=np.arange(0,66.1,6.0); t5h=np.append(t5h,r["t_dry_h"])
T5,C5=fields_at(t5h*3600)
sel5=[0,5,10,15,20]
tab5=pd.DataFrame({"t_h":np.round(t5h,3)})
for jj,d in zip(sel5,[0,0.5,1,1.5,2]): tab5[f"C_{d}cm"]=np.round(C5[:,jj],4)
tab5.to_csv(OUT/"paper_table5.csv",index=False,encoding="utf-8-sig")
print("\n表3/4(每0.5h):\n",tab34.to_string(index=False))
print("\n表5(每6h):\n",tab5.to_string(index=False))
print("\nDONE t_dry_h=",r["t_dry_h"])
