# -*- coding: utf-8 -*-
"""白参 Modified-Oswin (θ1,θ2,θ3) 单参数敏感性。
模型 a_w=1/[1+((θ1+θ2*Ts)/Cs)^θ3]（θ3 为 50.165℃ 折叠等效常数）。
原点=白参当前基准；横轴范围覆盖太极参值但不画太极参烘干点。"""
import os
for _v in ["OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"]:
    os.environ[_v]="1"
import sys, time
from pathlib import Path
import numpy as np
from multiprocessing import Pool, cpu_count
import wa_core as W

BASE=dict(t1=0.1272,t2=-0.000742,t3=2.06175)     # 白参当前基准（原点）
TAIJI=dict(t1=0.105100,t2=-0.0008439,t3=1.59460) # 太极参（仅界定横轴）

def _eval(arg):
    which,val,N,beta,rtol,maxstep=arg
    th=dict(s=BASE["t1"],t2=BASE["t2"],n=BASE["t3"])
    if which=="t1": th["s"]=val
    if which=="t2": th["t2"]=val
    if which=="t3": th["n"]=val
    r=W.integrate("mod_oswin",th["n"],0.11,N=N,beta=beta,end_days=5,rtol=rtol,
                  atol_T=1e-8,atol_C=1e-10,max_step_s=maxstep,theta_override=th)
    return which,val,(r["t_dry_h"] if r["ok"] else None),int(r.get("reached",False))

def run(which,values,N,workers=None,beta=2.5,rtol=1e-8,maxstep=300):
    jobs=[(which,float(v),N,beta,rtol,maxstep) for v in values]
    workers=workers or int(os.environ.get("MMW_CPU_WORKERS",min(30,cpu_count())))
    t0=time.time()
    with Pool(workers) as p: out=p.map(_eval,jobs,chunksize=1)
    out.sort(key=lambda x:x[1])
    print(f"\n### {which}  N={N}  {len(values)}点 {time.time()-t0:.1f}s")
    for _,v,t,rc in out:
        print(f"   {which}={v: .7f}  t={t if t is None else round(t,3)} h  reached={rc}")
    return out

if __name__=="__main__":
    mode=sys.argv[1] if len(sys.argv)>1 else "coarse"
    OUTDIR=Path(__file__).resolve().parent.parent/"results"/"wa_sens3"
    os.makedirs(OUTDIR,exist_ok=True)
    # 基准点
    tb=_eval(("t1",BASE["t1"],1601,2.5,1e-9,180))
    print("基准点(白参) N=1601:",tb)
    if mode=="coarse":
        run("t1",np.linspace(0.085,0.170,10),401)
        run("t2",np.linspace(-0.00150,0.00010,9),401)
        run("t3",np.linspace(1.45,2.75,10),401)
    elif mode=="fine":
        import csv
        # (lo,hi)：含太极参值与基准值，且收窄使 t 尽量不超 72h 太多
        RANGES={"t1":(0.095,0.133),"t2":(-0.001300,-0.000580),"t3":(1.500,2.550)}
        NP=61
        for which,(lo,hi) in RANGES.items():
            vals=list(np.linspace(lo,hi,NP))
            vals += [BASE[which], TAIJI[which]]           # 显式插入基准与太极参取点
            vals=sorted(set(round(float(v),9) for v in vals))
            out=run(which,vals,1601,beta=2.5,rtol=1e-9,maxstep=180)
            with open(OUTDIR/f"sens_{which}.csv","w",newline="",encoding="utf-8-sig") as f:
                w=csv.writer(f); w.writerow([which,"tdry_h","reached"])
                for _,v,t,rc in out: w.writerow([v,t,rc])
            ts=[t for _,v,t,rc in out if t is not None]
            print(f"   -> {which}: t范围 [{min(ts):.3f},{max(ts):.3f}]h, {len(out)}点已存 sens3/sens_{which}.csv")
