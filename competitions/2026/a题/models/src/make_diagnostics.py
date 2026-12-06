from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from drying_solver import load_inputs,properties,solve_case

p=argparse.ArgumentParser();p.add_argument("project",type=Path);a=p.parse_args();project=a.project.resolve();figdir=project/"figures"
plt.rcParams.update({"font.size":10,"axes.unicode_minus":False})

def node_weights(n):
    x=np.linspace(0,1,n); dx=1/(n-1); w=np.empty(n);w[0]=.5*(dx/2)**2;w[1:-1]=x[1:-1]*dx;w[-1]=.5*(1-(1-dx/2)**2);return w/w.sum()

env,rf,_=load_inputs(project)
q1=solve_case(project,1,nodes=401,latent=False,end_time_s=1800,max_step_s=15,rtol=5e-8)
ts=np.linspace(0,1800,361);t,c=q1.fields(ts);w=node_weights(q1.nodes);tavg=t@w-273.15
coef=2*25/(820*2600*.02)
def lumped_rhs(time,y): return [coef*(env.values(time)[0]-(y[0]+273.15))]
lump=solve_ivp(lumped_rhs,(0,1800),[28.0],t_eval=ts,rtol=1e-10,atol=1e-11).y[0]
fig,axs=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
axs[0].plot(ts/60,tavg,label="FVM volume average");axs[0].plot(ts/60,lump,"--",label="lumped baseline");axs[0].set(xlabel="Time (min)",ylabel="Temperature (C)");axs[0].legend();axs[0].grid(alpha=.25)
axs[1].plot(ts/60,lump-tavg,color="#b91c1c");axs[1].axhline(0,color="#111827",lw=1);axs[1].set(xlabel="Time (min)",ylabel="Lumped - FVM (C)");axs[1].grid(alpha=.25)
fig.savefig(figdir/"q1-lumped-baseline.png",dpi=240);plt.close(fig)

summary={"q1_lumped_max_abs_difference_c":float(np.max(np.abs(lump-tavg))),"q1_lumped_end_difference_c":float(lump[-1]-tavg[-1])}
for problem,name,end in [(3,"q3",4*86400),(4,"q4",3*86400)]:
    sol=solve_case(project,problem,nodes=801,latent=False,end_time_s=end,stop_at_dry=True,max_step_s=180,rtol=8e-7)
    ts=np.linspace(0,sol.finish_time_s,321);temp,moist=sol.fields(ts);w=node_weights(sol.nodes);avg=moist@w
    rho,cp,k,d=properties(problem,moist,temp);radii=sol.radii(ts);bi=8e-7*radii/np.maximum(d[:,-1],1e-30);flux=8e-7*(moist[:,-1]-np.array([env.values(x)[1] for x in ts]))
    fig,axs=plt.subplots(2,2,figsize=(10,7),constrained_layout=True)
    axs[0,0].plot(ts/3600,moist[:,0],label="center");axs[0,0].plot(ts/3600,avg,label="volume average");axs[0,0].plot(ts/3600,moist[:,-1],label="surface");axs[0,0].axhline(.15,color="#111827",ls="--");axs[0,0].set(ylabel="Moisture (kg/kg)");axs[0,0].legend()
    axs[0,1].semilogy(ts/3600,d[:,0],label="center");axs[0,1].semilogy(ts/3600,d[:,-1],label="surface");axs[0,1].set(ylabel="Diffusivity (m2/s)");axs[0,1].legend()
    axs[1,0].semilogy(ts/3600,bi,color="#7c3aed");axs[1,0].set(xlabel="Time (h)",ylabel="Surface mass Biot number")
    axs[1,1].plot(ts/3600,flux,color="#c2410c");axs[1,1].set(xlabel="Time (h)",ylabel="Boundary C-flux scale (m/s)")
    for ax in axs.flat: ax.grid(alpha=.25)
    fig.savefig(figdir/f"{name}-state-diagnostics.png",dpi=240);plt.close(fig)
    summary[name]={"finish_h":sol.finish_time_s/3600,"final_radius_cm":float(radii[-1]*100),"surface_biot_min":float(bi.min()),"surface_biot_max":float(bi.max()),"peak_boundary_c_flux_m_s":float(flux.max()),"average_moisture_at_finish":float(avg[-1]),"center_surface_diff_at_finish":float(moist[-1,0]-moist[-1,-1])}

(project/"experiments/results/diagnostics-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8");print(json.dumps(summary,ensure_ascii=False,indent=2))
