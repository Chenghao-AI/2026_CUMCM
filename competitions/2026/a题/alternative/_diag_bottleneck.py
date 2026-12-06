# -*- coding: utf-8 -*-
import time
import wa_core as W

print("=== A) 传质倍率 hm_mult -> 烘干时间（Halsey Ce=0.093,n=1.4）===")
for mult in [1,3,10,30,100,1000]:
    t0=time.time()
    r=W.integrate("mod_halsey",1.4,0.093,N=201,end_days=4,max_step_s=400,hm_mult=mult)
    print(f"hm_mult={mult:5d}  t_dry={r['t_dry_h']}  reached={r['reached']}  {time.time()-t0:.1f}s nfe={r['nfe']}")

print("\n=== B) Lewis 数扫描（mult=1）===")
for le in [0.7,0.8,0.9,1.0,1.1]:
    r=W.integrate("mod_halsey",1.4,0.093,N=201,end_days=4,max_step_s=400,le=le)
    print(f"Le={le:.1f}  hm0≈{W.hm_lewis(50,50,le):.4f} m/s  t_dry={r['t_dry_h']}")

print("\n=== C) 各模型 hm_mult=30（强表面传质）是否收敛同一扩散下限 ===")
best={"oswin":(0.45,0.095),"henderson":(1.15,0.090),"mod_henderson":(1.15,0.090),
      "mod_halsey":(1.4,0.093),"mod_chungpfost":(10.5,0.090),"mod_oswin":(2.0,0.093)}
for m,(n,ce) in best.items():
    r1=W.integrate(m,n,ce,N=201,end_days=4,max_step_s=400,hm_mult=1)
    r30=W.integrate(m,n,ce,N=201,end_days=4,max_step_s=400,hm_mult=30)
    print(f"{m:14s} mult=1:{r1['t_dry_h']:.3f}h  mult=30:{r30['t_dry_h']:.3f}h")
