from __future__ import annotations
import argparse,csv,json,math,time
from pathlib import Path
import numpy as np
from drying_solver import sample_physical, solve_case

def time_grid(step,finish):
    regular=np.arange(step,math.floor(finish/step)*step+0.1,step,dtype=float)
    return regular if abs(regular[-1]-finish)<1e-7 else np.r_[regular,finish]

def write_fixed(path,solution,times,field,radii=np.arange(0,.0200001,.001),chunk=2000):
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(["时间\\到药材中心的距离",*[f"{x*100:.1f}" for x in radii]])
        for start in range(0,len(times),chunk):
            ts=times[start:start+chunk]; temp,moist=sample_physical(solution,ts,radii); values=temp if field=="temperature" else moist
            for t,row in zip(ts,values): w.writerow([f"{t:.6f}".rstrip("0").rstrip("."),*[f"{v:.4f}" for v in row]])

def write_moving(path,solution,times,chunk=1000):
    fixed=np.arange(0,.0200001,.001)
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(["时间\\到药材中心的距离",*[f"{x*100:.1f}" for x in fixed[:-1]],"药材表面"])
        for start in range(0,len(times),chunk):
            ts=times[start:start+chunk]; _,moist=sample_physical(solution,ts,fixed[:-1]); _,nodes=solution.fields(ts)
            for t,row,surf in zip(ts,moist,nodes[:,-1]): w.writerow([f"{t:.6f}".rstrip("0").rstrip("."),*["" if not np.isfinite(v) else f"{v:.4f}" for v in row],f"{surf:.4f}"])

def main(project):
    out=project/"supporting/results/csv"; out.mkdir(parents=True,exist_ok=True); started=time.time()
    q1=solve_case(project,1,nodes=201,latent=False,end_time_s=1800,max_step_s=30,rtol=5e-7)
    q3=solve_case(project,3,nodes=1601,latent=False,end_time_s=4*86400,stop_at_dry=True,max_step_s=180,rtol=5e-7)
    q4=solve_case(project,4,nodes=1601,latent=False,end_time_s=3*86400,stop_at_dry=True,max_step_s=180,rtol=5e-7)
    t1=np.arange(1,1801,dtype=float); t2=time_grid(1,q3.finish_time_s); t3=time_grid(60,q3.finish_time_s); t4=time_grid(60,q4.finish_time_s)
    write_fixed(out/"result1-temperature.csv",q1,t1,"temperature"); write_fixed(out/"result1-moisture.csv",q1,t1,"moisture")
    write_fixed(out/"result2-temperature.csv",q3,t2,"temperature"); write_fixed(out/"result2-moisture.csv",q3,t2,"moisture")
    write_fixed(out/"result3-moisture.csv",q3,t3,"moisture"); write_moving(out/"result4-moisture.csv",q4,t4)
    manifest={"status":"completed","rows":{"result1":len(t1),"result2":len(t2),"result3":len(t3),"result4":len(t4)},"columns":{"result1":22,"result2":22,"result3":22,"result4":22},"finish_time_s":{"q3":q3.finish_time_s,"q4":q4.finish_time_s},"last_times_s":{"result1":float(t1[-1]),"result2":float(t2[-1]),"result3":float(t3[-1]),"result4":float(t4[-1])},"runtime_s":time.time()-started}
    (out/"csv-manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8"); print(json.dumps(manifest,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("project",type=Path);a=p.parse_args();main(a.project.resolve())
