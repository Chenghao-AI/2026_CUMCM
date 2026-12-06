# -*- coding: utf-8 -*-
import numpy as np, wa_core as W
r=W.integrate("mod_halsey",1.5,0.092,N=201,end_days=4,max_step_s=300,
              return_sol=True,rec_times=[10800])
sol=r["sol"]
print("t_dry_h",r["t_dry_h"])
print("sol.t range h:",sol.t[0]/3600,sol.t[-1]/3600," nsteps",len(sol.t))
print("has sol.sol:",sol.sol is not None)
for hh in [3,6,12,24,48,60,68]:
    try:
        y=sol.sol(hh*3600); print(f"  sol.sol({hh}h) ok maxC={max(y[len(r['r']):]):.4f}")
    except Exception as e:
        print(f"  sol.sol({hh}h) FAIL {e}")
