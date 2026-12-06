# -*- coding: utf-8 -*-
import os
for _v in ["OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"]: os.environ[_v]="1"
import wa_core as W
from wa_sens_grid import Ce_eq, BASE
cases=[(0.06360,2.06175),(0.06360,1.030875),(0.06360,3.092625),
       (0.07632,3.092625),(0.12720,2.06175),(0.16536,3.092625)]
for t1,t3 in cases:
    ce=Ce_eq(t1,BASE["t2"],t3)
    th=dict(s=t1,t2=BASE["t2"],n=t3)
    r=W.integrate("mod_oswin",t3,0.11,N=801,beta=2.5,end_days=8,rtol=1e-9,
                  atol_T=1e-9,atol_C=1e-11,max_step_s=180,theta_override=th)
    keys={k:r[k] for k in r if k not in ("grids","sol","history")}
    print(f"θ1={t1:.5f} θ3={t3:.5f} Ce={ce:.4f} | ok={r['ok']} reached={r.get('reached')} t={r.get('t_dry_h')}")
    print("    ",{k:(round(v,4) if isinstance(v,float) else v) for k,v in keys.items() if k not in ('ok','reached','t_dry_h','theta')})
