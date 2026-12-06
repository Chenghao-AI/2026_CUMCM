from __future__ import annotations
import argparse, json
from pathlib import Path
from drying_solver import solve_case

p = argparse.ArgumentParser()
p.add_argument("project", type=Path)
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
records=[]
for latent in (False, True):
    s=solve_case(a.project.resolve(),3,nodes=31,latent=latent,end_time_s=20*86400,stop_at_dry=True,rtol=3e-6,max_step_s=600)
    records.append({"latent":latent,"finish_time_s":s.finish_time_s,"finish_time_h":None if s.finish_time_s is None else s.finish_time_s/3600,"nfev":int(s.result.nfev)})
payload={"status":"completed","records":records}
a.output.resolve().write_text(json.dumps(payload,indent=2),encoding="utf-8")
print(json.dumps(payload,indent=2))
