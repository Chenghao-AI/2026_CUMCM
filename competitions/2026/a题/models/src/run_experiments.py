from __future__ import annotations
import argparse, csv, json, time
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from drying_solver import load_inputs, radial_divergence, sample_physical, solve_case

COLORS={"center":"#7c3aed","middle":"#0f766e","surface":"#c2410c","latent":"#dc2626","sensible":"#2563eb"}

def write_csv(path:Path, header, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(header); w.writerows(rows)

def rounded_rows(times, radii_cm, values, time_scale=1.0):
    return [[round(float(t/time_scale),6), *["" if not np.isfinite(v) else f"{v:.4f}" for v in row]] for t,row in zip(times,values)]

def main(project:Path):
    started=time.time(); result_dir=project/"experiments/results"; fig_dir=project/"figures"
    result_dir.mkdir(parents=True,exist_ok=True); fig_dir.mkdir(parents=True,exist_ok=True)
    production={}
    q1={lat:solve_case(project,1,nodes=201,latent=lat,end_time_s=1800,max_step_s=30,rtol=5e-7) for lat in (False,True)}
    q3={lat:solve_case(project,3,nodes=1601,latent=lat,end_time_s=4*86400,stop_at_dry=True,max_step_s=180,rtol=5e-7) for lat in (False,True)}
    q4={lat:solve_case(project,4,nodes=1601,latent=lat,end_time_s=3*86400,stop_at_dry=True,max_step_s=180,rtol=5e-7) for lat in (False,True)}
    fixed_r=np.array([0,.005,.01,.015,.02])
    q1_times=np.array([100,300,600,900,1200,1500,1800],float)
    q1_t,q1_c=sample_physical(q1[False],q1_times,fixed_r)
    write_csv(result_dir/"table1-temperature.csv",["time_s",*map(str,[0,.5,1,1.5,2])],rounded_rows(q1_times,fixed_r*100,q1_t))
    write_csv(result_dir/"table2-moisture.csv",["time_s",*map(str,[0,.5,1,1.5,2])],rounded_rows(q1_times,fixed_r*100,q1_c))
    q2_times=np.arange(1800,10801,1800,dtype=float)
    q2_t,q2_c=sample_physical(q3[False],q2_times,fixed_r)
    write_csv(result_dir/"table3-temperature.csv",["time_h",*map(str,[0,.5,1,1.5,2])],rounded_rows(q2_times,fixed_r*100,q2_t,3600))
    write_csv(result_dir/"table4-moisture.csv",["time_h",*map(str,[0,.5,1,1.5,2])],rounded_rows(q2_times,fixed_r*100,q2_c,3600))
    f3=q3[False].finish_time_s; f4=q4[False].finish_time_s
    q3_times=np.unique(np.r_[np.arange(21600,f3,21600),f3])
    _,q3_c=sample_physical(q3[False],q3_times,fixed_r)
    write_csv(result_dir/"table5-moisture.csv",["time_h",*map(str,[0,.5,1,1.5,2])],rounded_rows(q3_times,fixed_r*100,q3_c,3600))
    q4_times=np.unique(np.r_[np.arange(21600,f4,21600),f4])
    _,q4_fixed=sample_physical(q4[False],q4_times,fixed_r[:-1])
    _,q4_nodes=q4[False].fields(q4_times)
    q4_values=np.c_[q4_fixed,q4_nodes[:,-1]]
    write_csv(result_dir/"table6-moisture.csv",["time_h","0","0.5","1","1.5","surface"],rounded_rows(q4_times,np.array([0,.5,1,1.5,np.nan]),q4_values,3600))

    # Grid convergence and event-time convergence.
    convergence=[]
    grid_solutions={}
    for n in (201,401,801,1601):
        s1=q1[False] if n==201 else solve_case(project,1,nodes=n,latent=False,end_time_s=1800,max_step_s=30,rtol=5e-7)
        s3=q3[False] if n==1601 else solve_case(project,3,nodes=n,latent=False,end_time_s=4*86400,stop_at_dry=True,max_step_s=180,rtol=5e-7)
        s4=q4[False] if n==1601 else solve_case(project,4,nodes=n,latent=False,end_time_s=3*86400,stop_at_dry=True,max_step_s=180,rtol=5e-7)
        grid_solutions[n]=(s1,s3,s4)
        t1,c1=sample_physical(s1,q1_times,fixed_r)
        convergence.append({"nodes":n,"q1_temperature":t1,"q1_moisture":c1,"q3_finish_h":s3.finish_time_s/3600,"q4_finish_h":s4.finish_time_s/3600})
    ref=convergence[-1]
    conv_rows=[]
    for c in convergence:
        conv_rows.append([c["nodes"],np.max(np.abs(c["q1_temperature"]-ref["q1_temperature"])),np.max(np.abs(c["q1_moisture"]-ref["q1_moisture"])),c["q3_finish_h"],abs(c["q3_finish_h"]-ref["q3_finish_h"]),c["q4_finish_h"],abs(c["q4_finish_h"]-ref["q4_finish_h"])])
    write_csv(result_dir/"grid-convergence.csv",["nodes","q1_max_abs_T_C","q1_max_abs_C","q3_finish_h","q3_abs_diff_from_1601_h","q4_finish_h","q4_abs_diff_from_1601_h"],conv_rows)

    # Boundary and shrinkage sensitivities on the accepted pilot grid.
    sensitivity=[]
    for problem,end in ((3,4*86400),(4,3*86400)):
        for mult in (.8,1.0,1.2):
            s=solve_case(project,problem,nodes=401,latent=False,end_time_s=end,stop_at_dry=True,max_step_s=180,rtol=8e-7,mass_transfer_multiplier=mult)
            sensitivity.append([problem,"mass-transfer",mult,s.finish_time_s/3600])
    fixed_q4=solve_case(project,4,nodes=401,latent=False,end_time_s=8*86400,stop_at_dry=True,max_step_s=180,rtol=8e-7,moving_override=False)
    sensitivity.append([4,"fixed-radius-ablation",0.0,fixed_q4.finish_time_s/3600 if fixed_q4.finish_time_s else np.nan])
    sensitivity.extend([[3,"latent",1.0,q3[True].finish_time_s/3600],[4,"latent",1.0,q4[True].finish_time_s/3600]])
    write_csv(result_dir/"sensitivity.csv",["problem","factor","level","finish_time_h"],sensitivity)

    # Exact conservative operator checks.
    n=101; u=np.full(n,2.55); a=np.linspace(1e-9,2e-9,n)
    invariant=float(np.max(np.abs(radial_divergence(u,a,.02,0.0))))
    rng=np.random.default_rng(20260910); ur=0.2+rng.random(n); ar=1e-9*(1+rng.random(n)); fs=-8e-7*(ur[-1]-.05)
    div=radial_divergence(ur,ar,.02,fs); dr=.02/(n-1); rr=np.linspace(0,.02,n); weights=np.empty(n); weights[0]=.5*(dr/2)**2; weights[1:-1]=rr[1:-1]*dr; weights[-1]=.5*(.02**2-(.02-dr/2)**2)
    conservation=float(abs(np.dot(weights,div)-.02*fs)/max(abs(.02*fs),1e-30))

    # Figures.
    fig,axs=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
    for ti in [300,900,1800]:
        tt,cc=sample_physical(q1[False],np.array([ti]),np.linspace(0,.02,101))
        axs[0].plot(np.linspace(0,2,101),tt[0],label=f"{ti}s"); axs[1].plot(np.linspace(0,2,101),cc[0],label=f"{ti}s")
    axs[0].set(xlabel="Radius (cm)",ylabel="Temperature (C)"); axs[1].set(xlabel="Radius (cm)",ylabel="Moisture (kg/kg)")
    for ax in axs: ax.grid(alpha=.25); ax.legend()
    fig.savefig(fig_dir/"q1-radial-profiles.png",dpi=240); plt.close(fig)

    ts=np.linspace(0,14400,241); x=np.array([0,.01,.02])
    fig,axs=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
    for latent,label,color in [(False,"without latent",COLORS["sensible"]),(True,"with latent",COLORS["latent"])]:
        # Q3 solution contains the first 4 h and uses the same appendix-3 properties.
        tt,_=sample_physical(q3[latent],ts,x)
        axs[0].plot(ts/3600,tt[:,0],color=color,label=label+" center")
        axs[1].plot(ts/3600,tt[:,-1],color=color,label=label+" surface")
    axs[0].set(xlabel="Time (h)",ylabel="Center temperature (C)"); axs[1].set(xlabel="Time (h)",ylabel="Surface temperature (C)")
    for ax in axs: ax.grid(alpha=.25); ax.legend()
    fig.savefig(fig_dir/"latent-boundary-comparison.png",dpi=240); plt.close(fig)

    fig,ax=plt.subplots(figsize=(8,4.5),constrained_layout=True)
    for hour in [6,24,72,168,240, f3/3600]:
        _,cc=sample_physical(q3[False],np.array([hour*3600]),np.linspace(0,.02,101))
        ax.plot(np.linspace(0,2,101),cc[0],label=f"{hour:.1f}h")
    ax.axhline(.15,color="#111827",ls="--",lw=1,label="threshold"); ax.set(xlabel="Radius (cm)",ylabel="Moisture (kg/kg)"); ax.grid(alpha=.25); ax.legend(ncol=2)
    fig.savefig(fig_dir/"q3-moisture-profiles.png",dpi=240); plt.close(fig)

    fig,ax=plt.subplots(figsize=(8,4.5),constrained_layout=True)
    for hour in [6,18,36,48,f4/3600]:
        rad=float(q4[False].radii(hour*3600)[0]); _,cc=q4[False].fields(hour*3600)
        ax.plot(np.linspace(0,rad*100,q4[False].nodes),cc[0],label=f"{hour:.1f}h, R={rad*100:.2f}cm")
    ax.axhline(.15,color="#111827",ls="--",lw=1); ax.set(xlabel="Current radius (cm)",ylabel="Moisture (kg/kg)"); ax.grid(alpha=.25); ax.legend(fontsize=8)
    fig.savefig(fig_dir/"q4-moving-profiles.png",dpi=240); plt.close(fig)

    fig,ax=plt.subplots(figsize=(7,4),constrained_layout=True)
    labels=["Q3 no latent","Q3 latent","Q4 no latent","Q4 latent"]
    vals=[q3[False].finish_time_s/3600,q3[True].finish_time_s/3600,q4[False].finish_time_s/3600,q4[True].finish_time_s/3600]
    bars=ax.bar(labels,vals,color=[COLORS["sensible"],COLORS["latent"],COLORS["sensible"],COLORS["latent"]]); ax.bar_label(bars,fmt="%.1f h"); ax.set_ylabel("Drying time (h)"); ax.tick_params(axis="x",rotation=15); ax.grid(axis="y",alpha=.25)
    fig.savefig(fig_dir/"drying-time-comparison.png",dpi=240); plt.close(fig)

    fig,axs=plt.subplots(1,2,figsize=(9,4),constrained_layout=True)
    ns=[r[0] for r in conv_rows]; axs[0].plot(ns,[r[4] for r in conv_rows],"o-"); axs[1].plot(ns,[r[6] for r in conv_rows],"o-")
    axs[0].set(title="Q3",xlabel="Radial nodes",ylabel="|time - 201-node| (h)"); axs[1].set(title="Q4",xlabel="Radial nodes",ylabel="|time - 201-node| (h)")
    for ax in axs: ax.grid(alpha=.25)
    fig.savefig(fig_dir/"grid-convergence.png",dpi=240); plt.close(fig)

    environment, radius_fn, input_meta=load_inputs(project)
    production={
      "status":"completed","input_meta":input_meta,"backend":"CPU/SciPy sparse BDF","nodes":{"q1":201,"q2_q3_q4":1601},
      "primary_boundary":{"moisture":"Robin, hm=8e-7 m/s","temperature":"convective without latent","environment_tail":"hold last observation"},
      "q3_finish_time_s":f3,"q3_finish_time_h":f3/3600,"q4_finish_time_s":f4,"q4_finish_time_h":f4/3600,
      "latent":{"q3_finish_time_h":q3[True].finish_time_s/3600,"q4_finish_time_h":q4[True].finish_time_s/3600},
      "checks":{"constant_field_zero_flux_max_abs":invariant,"finite_volume_conservation_relative_residual":conservation},
      "grid_convergence": [{"nodes":r[0],"q1_max_abs_T_C":r[1],"q1_max_abs_C":r[2],"q3_finish_h":r[3],"q3_diff_from_1601_h":r[4],"q4_finish_h":r[5],"q4_diff_from_1601_h":r[6]} for r in conv_rows],
      "runtime_s":time.time()-started
    }
    (result_dir/"model-summary.json").write_text(json.dumps(production,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(production,ensure_ascii=False,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("project",type=Path); a=p.parse_args(); main(a.project.resolve())
