from __future__ import annotations
import argparse,csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from drying_solver import properties,solve_case

p=argparse.ArgumentParser();p.add_argument("project",type=Path);a=p.parse_args();project=a.project.resolve();figdir=project/"figures"
plt.rcParams.update({"font.size":10,"axes.unicode_minus":False})
q3=solve_case(project,3,nodes=801,latent=False,end_time_s=4*86400,stop_at_dry=True,max_step_s=180,rtol=8e-7)
q4=solve_case(project,4,nodes=801,latent=False,end_time_s=3*86400,stop_at_dry=True,max_step_s=180,rtol=8e-7)
for sol,name in [(q3,"q3"),(q4,"q4")]:
    ts=np.linspace(0,sol.finish_time_s,241); _,c=sol.fields(ts); x=np.linspace(0,1,sol.nodes); xo=np.linspace(0,1,121); ci=np.asarray([np.interp(xo,x,row) for row in c])
    fig,ax=plt.subplots(figsize=(8,4.5),constrained_layout=True)
    im=ax.pcolormesh(xo,ts/3600,ci,shading="auto",cmap="YlGnBu_r"); fig.colorbar(im,ax=ax,label="Moisture (kg/kg)")
    ax.set(xlabel="Normalized radius r/R(t)",ylabel="Time (h)",title=f"{name.upper()} full-domain moisture evolution")
    fig.savefig(figdir/f"{name}-moisture-heatmap.png",dpi=240);plt.close(fig)

c=np.geomspace(.05,2.55,300)
fig,axs=plt.subplots(1,2,figsize=(10,4.2),constrained_layout=True)
for problem,ax,title in [(3,axs[0],"Appendix 3"),(4,axs[1],"Appendix 4")]:
    for tc in (30,40,50):
        _,_,_,d=properties(problem,c,np.full_like(c,tc+273.15));ax.loglog(c,d,label=f"{tc} C")
    ax.axvline(.15,color="#111827",ls="--",lw=1);ax.set(title=title,xlabel="Moisture C (kg/kg)",ylabel="Diffusivity D (m2/s)");ax.grid(which="both",alpha=.25);ax.legend()
fig.savefig(figdir/"diffusivity-mechanism.png",dpi=240);plt.close(fig)

rows=[]
with (project/"experiments/results/tail-sensitivity.csv").open(encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
fig,axs=plt.subplots(1,2,figsize=(10,4.5),constrained_layout=True)
for ax,problem in zip(axs,(3,4)):
    subset=[r for r in rows if int(r["problem"])==problem];base=float(next(r for r in subset if r["scenario"]=="baseline")["finish_time_h"])
    labs=[r["scenario"].replace("tail_","") for r in subset if r["scenario"]!="baseline"];vals=[float(r["finish_time_h"])-base for r in subset if r["scenario"]!="baseline"]
    colors=["#dc2626" if v>0 else "#2563eb" for v in vals];bars=ax.barh(labs,vals,color=colors);ax.axvline(0,color="#111827",lw=1);ax.bar_label(bars,fmt="%+.2f h");ax.set(title=f"Q{problem}",xlabel="Change in drying time (h)");ax.grid(axis="x",alpha=.25)
fig.savefig(figdir/"tail-sensitivity.png",dpi=240);plt.close(fig)

ts=np.linspace(0,q4.finish_time_s,241);rs=q4.radii(ts)*100
fig,ax=plt.subplots(figsize=(8,4),constrained_layout=True);ax.plot(ts/3600,rs,color="#15803d",lw=2);ax.fill_between(ts/3600,rs,2,color="#bbf7d0",alpha=.5);ax.set(xlabel="Time (h)",ylabel="Radius (cm)",title="Measured moving boundary used by Q4");ax.grid(alpha=.25);fig.savefig(figdir/"q4-radius-during-drying.png",dpi=240);plt.close(fig)
print("paper figures completed")
