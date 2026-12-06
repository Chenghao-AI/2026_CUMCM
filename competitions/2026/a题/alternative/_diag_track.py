# -*- coding: utf-8 -*-
import os
for _v in ["OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"]: os.environ[_v]="1"
import numpy as np, wa_core as W
hrs=np.array([12,24,48,72,96,144,192.])*3600.0
def track(t1,t3,end=8.0,N=801):
    th=dict(s=t1,t2=-0.000742,n=t3)
    r=W.integrate("mod_oswin",t3,0.11,N=N,beta=2.5,end_days=end,rtol=1e-9,
                  atol_T=1e-9,atol_C=1e-11,max_step_s=300,theta_override=th,rec_times=hrs)
    print(f"\nθ1={t1:.5f} θ3={t3:.4f} reached={r.get('reached')} t={r.get('t_dry_h')} nfe={r['nfe']}")
    print("  h:    "+" ".join(f"{h:7.0f}" for h in hrs/3600))
    if "rec" in r:
        print("  中心C:"+" ".join(f"{q[2]:7.3f}" for q in r["rec"]))
        print("  表面C:"+" ".join(f"{q[3]:7.3f}" for q in r["rec"]))
track(0.12720,2.06175)   # 基准
track(0.06360,2.06175)   # θ1 -50%（疑似结壳）
track(0.06360,1.03088)   # θ1 -50%, θ3 -50%
