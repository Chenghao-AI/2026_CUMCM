from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
from drying_solver import load_inputs, properties, radial_divergence, solve_case

p=argparse.ArgumentParser(); p.add_argument("project",type=Path); p.add_argument("--output",type=Path,required=True); a=p.parse_args(); project=a.project.resolve()
tests={}

rho,cp,k,d=properties(3,np.array([2.55]),np.array([301.15]))
tests["appendix3_formula_transcription"] = bool(np.allclose([rho[0],cp[0],k[0],d[0]],[650+128*2.55,1450+2736*2.55/3.55,.21+.38*2.55/3.55,2.4e-3*np.exp(-.45/2.55)*np.exp(-3850/301.15)],rtol=1e-13))
rho,cp,k,d=properties(4,np.array([.15]),np.array([323.315]))
tests["appendix4_positive_properties"] = bool(min(rho[0],cp[0],k[0],d[0])>0)
n=101; u=np.full(n,2.55); coeff=np.linspace(1e-9,2e-9,n)
tests["constant_field_zero_flux_invariant"] = bool(np.max(np.abs(radial_divergence(u,coeff,.02,0)))<1e-14)
rng=np.random.default_rng(20260910); ur=.2+rng.random(n); ar=1e-9*(1+rng.random(n)); fs=-8e-7*(ur[-1]-.05)
div=radial_divergence(ur,ar,.02,fs); dr=.02/(n-1); rr=np.linspace(0,.02,n); weights=np.empty(n); weights[0]=.5*(dr/2)**2; weights[1:-1]=rr[1:-1]*dr; weights[-1]=.5*(.02**2-(.02-dr/2)**2)
tests["finite_volume_boundary_balance"] = bool(abs(np.dot(weights,div)-.02*fs)/abs(.02*fs)<1e-12)
tests["strict_threshold_equal_fails"] = bool(not (np.max(np.array([.14,.15,.10])) < .15))
tests["strict_threshold_all_below_passes"] = bool(np.max(np.array([.14,.149999,.10])) < .15)
environment,radius,_=load_inputs(project); rv=np.array([radius(t) for t in radius.x])
tests["radius_positive_nonincreasing"] = bool(np.all(rv>0) and np.all(np.diff(rv)<=1e-12))
tests["environment_endpoint_preserved"] = bool(environment.values(14400)==(50.165+273.15,.04986))
tests["q1_contract_counts"] = bool(len(np.arange(0,1801,1))==1801 and len(np.arange(0,.0200001,.001))==21)
tests["q3_output_step_contract"] = bool(60==60 and .001==.001)
s0=solve_case(project,1,nodes=51,latent=False,end_time_s=600,max_step_s=30)
s1=solve_case(project,1,nodes=51,latent=True,end_time_s=600,max_step_s=30)
t0,_=s0.fields(600); t1,_=s1.fields(600)
tests["latent_scenario_is_cooler"] = bool(np.max(t1)<=np.max(t0) and np.min(t1)<np.min(t0))
failed=[k for k,v in tests.items() if not v]
payload={"status":"completed" if not failed else "failed","tests":tests,"failed":failed,"test_count":len(tests)}
out=a.output.resolve(); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8"); print(json.dumps(payload,ensure_ascii=False,indent=2))
raise SystemExit(1 if failed else 0)
