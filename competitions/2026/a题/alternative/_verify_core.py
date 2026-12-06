# -*- coding: utf-8 -*-
import time, math
import numpy as np
import wa_core as W

print("=== 1) 复现占位 Modified-Halsey A=-2.72,B=-0.01,n=1.37 ===")
theta_ph = {"s": math.exp(-2.72), "n": 1.37, "t2": -0.01}
Ce = W.equilibrium_Ce("mod_halsey", theta_ph, T_c=W.TAIL_T_C)
print(f"平衡含水率 Ce(50.165C,RH_tail) = {Ce:.5f}  (替代程序诊断=0.15695)")
aw015 = float(W.water_activity("mod_halsey", np.array([0.15]), W.TAIL_T_C, theta_ph)[0])
print(f"aw(C=0.15) = {aw015:.4f}  (RH_tail={0.604:.3f}, aw<RH => Ce>0.15 不达标)")

print("\n=== 2) 尺度反解自洽性（各模型 Ce=0.12, n=文献中值, t2=0）===")
nm = {"oswin":0.55,"henderson":1.3,"mod_henderson":1.3,"mod_halsey":1.4,
      "mod_chungpfost":8.0,"mod_oswin":1.4}
for m in W.MODELS:
    s,RH = W.scale_from_Ce(m,0.12,nm[m],0.0)
    th={"s":s,"n":nm[m],"t2":0.0}
    ceb=W.equilibrium_Ce(m,th)
    print(f"{m:14s} s={s:10.5g} RH*={RH:.4f}  反解Ce={ceb:.5f} (应=0.12)")

print("\n=== 3) 占位 Halsey 长积分（40天，应不达标、maxC 渐近 Ce）===")
t0=time.time()
r=W.integrate("mod_halsey",1.37,0.157,theta_override=theta_ph,N=161,end_days=40,
              max_step_s=600,return_sol=True)
dt=time.time()-t0
print(f"ok={r['ok']} reached={r['reached']} nfe={r['nfe']} 耗时={dt:.1f}s")
if r["ok"]:
    sol=r["sol"]; N=len(r["r"])
    for td in [0.125,1,4,10,40]:
        y=sol.sol(td*86400); C=y[N:]
        print(f"  t={td:5.1f}d  maxC={C.max():.5f} surfC={C[-1]:.5f} centerT={y[0]:.3f} surfT={y[N-1]:.3f}")

print("\n=== 4) 可达标例子 Halsey Ce=0.12,n=1.37 看烘干时间量级 ===")
t0=time.time()
r2=W.integrate("mod_halsey",1.37,0.12,N=161,end_days=6,max_step_s=300)
print(f"ok={r2['ok']} reached={r2['reached']} t_dry={r2['t_dry_h']} h  nfe={r2['nfe']} 耗时={time.time()-t0:.1f}s")
