# -*- coding: utf-8 -*-
"""
================================================================================
白参解吸 Modified Oswin —— θ2 单参数敏感性 + θ1×θ3 联合敏感性（高保真）
--------------------------------------------------------------------------------
【后续微调只改本文件顶部 CONFIG 区即可】
  BASE      白参基准三参数（图三，敏感性中心/原点）
  PCTS      相对基准的变化档位（图一标准：-50%..+50% 共 11 档）
  N_GRID    FVM 网格数（数值精度；1601 已网格收敛，误差<0.002h）
  END_DAYS  最长积分天数（慢工况/接近不收敛时用）
  RH_INF/T_RAIL  终态环境相对湿度/温度（来自附件1尾段），用于解析预判平衡含水
模型： a_w(Cs,Ts)=1/[1+((θ1+θ2*Ts)/Cs)^θ3]，θ3 为 50.165℃ 折叠等效常数。
输出： sens_grid/sens_theta2_bar.csv、sens_grid/grid_theta1_theta3.csv
================================================================================
"""
import os
for _v in ["OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"]:
    os.environ[_v]="1"
import sys, time, csv
import numpy as np
from multiprocessing import Pool, cpu_count
import wa_core as W

# ============== CONFIG（微调区） ==============
BASE   = dict(t1=0.1272, t2=-0.000742, t3=2.06175)   # 白参基准（中心）
PCTS   = [round(x,3) for x in np.linspace(-0.5,0.5,11)]  # -50%..+50% 11档
N_GRID = 1601
RTOL   = 1e-9
END_DAYS = 8.0
RH_INF = 0.604       # 附件1尾段 T=50.165℃、w=0.04986 换算的平衡相对湿度
T_RAIL = 50.165
OUTDIR = "sens_grid"
# =============================================

def Ce_eq(th1, th2, th3, T=T_RAIL, RH=RH_INF):
    """终态平衡干基含水：a_w(Ce)=RH 解析反解。Ce>=0.15 则永远烘不到0.15。"""
    K = th1 + th2*T
    q = 1.0/RH - 1.0
    return K/(q**(1.0/th3))

def _eval(arg):
    th1,th2,th3,N,end_days,rtol = arg
    th=dict(s=th1,t2=th2,n=th3)
    r=W.integrate("mod_oswin",th3,0.11,N=N,beta=2.5,end_days=end_days,rtol=rtol,
                  atol_T=1e-9,atol_C=1e-11,max_step_s=180,theta_override=th)
    return th1,th2,th3,(r["t_dry_h"] if r["ok"] and r.get("reached") else None),int(bool(r.get("reached")))

def pool_map(jobs, workers=None):
    workers=workers or int(os.environ.get("MMW_CPU_WORKERS",min(30,cpu_count())))
    t0=time.time()
    with Pool(workers) as p: out=p.map(_eval,jobs,chunksize=1)
    print(f"   {len(jobs)}个积分点, {workers}进程, {time.time()-t0:.1f}s")
    return out

def part_theta2():
    """θ2 单参数 11 档（θ1/θ3 固定为白参基准）。"""
    vals=[BASE["t2"]*(1+p) for p in PCTS]
    jobs=[(BASE["t1"],v,BASE["t3"],N_GRID,6.0,RTOL) for v in vals]
    out=pool_map(jobs)
    # 基准 Δt=0
    rows=[]
    t0=None
    for p,(t1,t2,t3,t,rc) in zip(PCTS,out):
        if abs(p)<1e-12: t0=t
    for p,(t1,t2,t3,t,rc) in zip(PCTS,out):
        rows.append([p,t2,t,(t-t0) if (t is not None and t0 is not None) else None,rc])
    os.makedirs(OUTDIR,exist_ok=True)
    with open(f"{OUTDIR}/sens_theta2_bar.csv","w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(["相对变化pct","theta2","tdry_h","delta_t_h","reached"]); w.writerows(rows)
    print("\n=== θ2 单参数（Δt=t-t0） ===")
    for p,t2,t,dt,rc in rows:
        print(f"  p={p*100:+.0f}%  θ2={t2: .7f}  t={t if t is None else round(t,4)}  Δt={dt if dt is None else round(dt,4)}  reach={rc}")
    return rows

def part_grid():
    """θ1×θ3 各11档联合（θ2 固定白参基准）；平衡Ce>=0.15 的格解析判为不收敛，不积分。"""
    v1=[BASE["t1"]*(1+p) for p in PCTS]
    v3=[BASE["t3"]*(1+p) for p in PCTS]
    jobs=[]; meta={}
    n_skip=0
    for a in v1:
        for b in v3:
            ce=Ce_eq(a,BASE["t2"],b)
            meta[(a,b)]=ce
            if ce>=0.15:
                n_skip+=1                      # 渐近平衡含水高于阈值，永不达标
            else:
                jobs.append((a,BASE["t2"],b,N_GRID,END_DAYS,RTOL))
    print(f"\n=== θ1×θ3 联合：共{len(v1)*len(v3)}格，{n_skip}格解析判定不收敛，实际积分{len(jobs)}格 ===")
    out=pool_map(jobs)
    res={}
    for t1,t2,t3,t,rc in out: res[(round(t1,12),round(t3,12))]=(t,rc)
    os.makedirs(OUTDIR,exist_ok=True)
    with open(f"{OUTDIR}/grid_theta1_theta3.csv","w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(["theta1","pct1","theta3","pct3","Ce_eq","tdry_h","reached"])
        for i,a in enumerate(v1):
            for j,b in enumerate(v3):
                ce=meta[(a,b)]; key=(round(a,12),round(b,12))
                if key in res: t,rc=res[key]
                else: t,rc=None,0   # 不收敛
                w.writerow([a,PCTS[i],b,PCTS[j],round(ce,5),t,rc])
    nreach=sum(1 for k,(t,rc) in res.items() if rc==1)
    print(f"  达标格 {nreach}，不收敛格 {n_skip}；已存 {OUTDIR}/grid_theta1_theta3.csv")
    # 打印缩略矩阵
    print("\n  t(h)缩略（行θ1 -50%→+50%，列θ3 -50%→+50%，×=不收敛）:")
    for a in v1:
        line=[]
        for b in v3:
            ce=meta[(a,b)]; key=(round(a,12),round(b,12))
            if key in res and res[key][1]==1: line.append(f"{res[key][0]:7.2f}")
            else: line.append("    ×  ")
        print(f"  θ1={a:.5f}: "+" ".join(line[::2]))

if __name__=="__main__":
    which=sys.argv[1] if len(sys.argv)>1 else "all"
    if which in ("t2","all"): part_theta2()
    if which in ("grid","all"): part_grid()
