# -*- coding: utf-8 -*-
import os
for _v in ["OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"]: os.environ[_v]="1"
import wa_core as W
th=dict(s=0.1272,t2=-0.000742,n=2.06175)
res={}
for N in [801,1601,3201]:
    r=W.integrate("mod_oswin",2.06175,0.11,N=N,beta=2.5,end_days=5,rtol=1e-9,
                  atol_T=1e-9,atol_C=1e-11,max_step_s=180,theta_override=th)
    res[N]=r["t_dry_h"]; print(f"N={N:5d}  t={r['t_dry_h']:.5f} h")
import numpy as np
t800,t1600,t3200=res[801],res[1601],res[3201]
order=np.log2(abs(t800-t1600)/abs(t1600-t3200)) if t1600!=t3200 else float('nan')
tex=t3200+(t3200-t1600)/(2**order-1)
print(f"Richardson 表观阶 = {order:.3f}")
print(f"Richardson 外推值 = {tex:.5f} h")
print(f"N=1601 相对外推值误差 = {abs(t1600-tex)/tex*100:.4f}%  ({abs(t1600-tex):.4f} h = {abs(t1600-tex)*60:.2f} min)")
