from __future__ import annotations
import argparse,json,time
from pathlib import Path
from drying_solver import solve_case
p=argparse.ArgumentParser(); p.add_argument("project",type=Path); p.add_argument("--output",type=Path,required=True); a=p.parse_args()
rows=[]
for problem,end in ((3,4*86400),(4,3*86400)):
  for n in (201,401,801):
    t=time.time(); s=solve_case(a.project.resolve(),problem,nodes=n,latent=False,end_time_s=end,stop_at_dry=True,max_step_s=180,rtol=5e-7)
    rows.append({"problem":problem,"nodes":n,"finish_h":None if s.finish_time_s is None else s.finish_time_s/3600,"runtime_s":time.time()-t,"nfev":int(s.result.nfev)})
payload={"status":"completed","records":rows}; a.output.resolve().write_text(json.dumps(payload,indent=2),encoding="utf-8"); print(json.dumps(payload,indent=2))
