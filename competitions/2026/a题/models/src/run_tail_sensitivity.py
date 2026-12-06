from __future__ import annotations
import argparse,csv,json
from pathlib import Path
from drying_solver import solve_case
p=argparse.ArgumentParser(); p.add_argument("project",type=Path); p.add_argument("--output",type=Path,required=True); a=p.parse_args(); project=a.project.resolve()
scenarios=[("baseline",0,0),("tail_T_minus_2C",-2,0),("tail_T_plus_2C",2,0),("tail_C_minus_0.01",0,-.01),("tail_C_plus_0.01",0,.01)]
rows=[]
for problem,end in ((3,4*86400),(4,3*86400)):
 for name,dt,dc in scenarios:
  s=solve_case(project,problem,nodes=801,latent=False,end_time_s=end,stop_at_dry=True,max_step_s=180,rtol=8e-7,tail_temperature_offset_c=dt,tail_moisture_offset=dc)
  rows.append({"problem":problem,"scenario":name,"tail_temperature_offset_c":dt,"tail_moisture_offset":dc,"finish_time_h":s.finish_time_s/3600})
out=a.output.resolve(); out.parent.mkdir(parents=True,exist_ok=True)
with out.open("w",newline="",encoding="utf-8-sig") as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(json.dumps(rows,indent=2))
