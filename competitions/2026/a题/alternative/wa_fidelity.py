# -*- coding: utf-8 -*-
"""阶段4：生产级高保真复算。表面加密非均匀网格三级(401/801/1601)，rtol=1e-9，
输出每模型 Q2(3h) 标准11点剖面、Q3 达标时间、烘干历史、表面蒸发历史与网格收敛。"""
import os, sys, json, time
for _v in ["OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"]:
    os.environ[_v]="4"
import numpy as np
import pandas as pd
import wa_core as W

# 统一物理锚：平衡干基含水 Ce=0.092（U型底部、对Ce扰动最稳健）；形状取各模型文献中值
REP = {
    "oswin":         dict(n=0.45, Ce=0.092),
    "henderson":     dict(n=1.20, Ce=0.092),
    "mod_henderson": dict(n=1.20, Ce=0.092),
    "mod_halsey":    dict(n=1.50, Ce=0.092),
    "mod_chungpfost":dict(n=10.5, Ce=0.092),
    "mod_oswin":     dict(n=2.00, Ce=0.092),
}
XI = np.round(np.linspace(0,1,11),2)
GRIDS=[401,801,1601]
Q2_T=3*3600.0
HIST_H=[0,0.25,0.5,1,2,3,6,12,24,36,48,54,60,66,69]

def surf_flux(model,theta,t,Ts,Cs,le=0.9):
    Tinf,w=ENV(t)
    aw=float(W.water_activity(model,np.array([Cs]),Ts,theta)[0])
    rvs=aw*float(W.p_sat_pa(Ts))/(W.R_V*(Ts+273.15))
    rvi,RH,_=W.ambient_from_w(w,Tinf)
    hm=W.hm_lewis(Ts,Tinf,le)
    return hm*(rvs-rvi),RH,aw,hm
ENV=None; __env=None

def run_one(model, grids=GRIDS, beta=2.5):
    global ENV
    ENV=W.load_environment(__import__("pathlib").Path(W.__file__).parent.parent/"data"/"processed"/"environment.csv")
    p=REP[model]; res={"model":model,**p,"grids":{}}
    finest_sol=None
    for N in grids:
        t0=time.time()
        r=W.integrate(model,p["n"],p["Ce"],N=N,beta=beta,end_days=4,
                      rtol=1e-9,atol_T=1e-9,atol_C=1e-11,max_step_s=180,
                      return_sol=True,rec_times=[Q2_T],hm_mult=1.0)
        dt=time.time()-t0
        if not r["ok"]:
            print(model,N,"FAIL",r.get("message")); continue
        res["grids"][str(N)]=dict(t_dry_h=r["t_dry_h"],nfe=r["nfe"],wall_s=round(dt,1),
                                  theta=r["theta"],rec3h=r["rec"][0])
        if N==grids[-1]: finest_sol=(r["r"],r["sol"],r["theta"])
        print(f"{model:14s} N={N:5d} t_dry={r['t_dry_h']:.5f}h nfe={r['nfe']} {dt:.1f}s")
    # Richardson 表观阶
    g=res["grids"]
    if all(str(k) in g for k in grids):
        f=lambda N:g[str(N)]["t_dry_h"]
        h1,h2,h3=f(grids[0]),f(grids[1]),f(grids[2])
        denom=(h2-h3); order=np.log2(abs((h1-h2)/denom)) if abs(denom)>1e-9 else float('nan')
        res["richardson_order"]=float(order)
        res["t_dry_extrap_h"]=float(h3+(h3-h2)/(2**order-1)) if order==order else h3
    if finest_sol is None: return res
    # 最细网格剖面与历史
    rr,sol,theta=finest_sol; N=len(rr)
    y3=sol.sol(Q2_T); T3,C3=y3[:N],y3[N:]
    rq=W.R_M*XI
    res["q2_3h"]=dict(xi=XI.tolist(),
        T=[float(np.interp(x,rr/W.R_M,T3)) for x in XI],
        C=[float(np.interp(x,rr/W.R_M,np.maximum(C3,0))) for x in XI])
    rows=[]
    td=res["grids"][str(grids[-1])]["t_dry_h"]
    for hh in HIST_H+[td]:
        tt=hh*3600
        if tt>td*3600+1: continue
        y=sol.sol(tt); Tt,Ct=y[:N],np.maximum(y[N:],0)
        Ts,Cs=float(Tt[-1]),float(Ct[-1])
        J,RHi,aw,hm=surf_flux(model,theta,tt,Ts,Cs)
        rows.append(dict(t_h=hh,maxC=float(Ct.max()),centerC=float(Ct[0]),surfC=Cs,
                         centerT=float(Tt[0]),surfT=Ts,J=J,RHinf=RHi,aw_s=aw,hm=hm))
    res["history"]=rows
    return res

if __name__=="__main__":
    models=sys.argv[1:] or ["mod_halsey"]
    os.makedirs("fidelity",exist_ok=True)
    allres={}
    for m in models:
        allres[m]=run_one(m)
    for m,r in allres.items():
        with open(f"fidelity/fid_{m}.json","w",encoding="utf-8") as f:
            json.dump(r,f,ensure_ascii=False,indent=1)
        if "history" in r:
            pd.DataFrame(r["history"]).to_csv(f"fidelity/hist_{m}.csv",index=False,encoding="utf-8-sig")
    print("\n=== 汇总 ===")
    for m,r in allres.items():
        g=r["grids"]; f=g.get(str(GRIDS[-1]),{})
        print(f"{m:14s} t_dry(1601)={f.get('t_dry_h')}  Richardson阶={r.get('richardson_order')}")
