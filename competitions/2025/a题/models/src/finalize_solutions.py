"""Select validated best-found candidates and produce the canonical result set.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04. Selection uses only independently recomputed
strict-cover durations; no external reported objective is used.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from optimize_strategies import plan_record, save_json
from refine_candidates import refine_single
from smoke_geometry import BombPlan, collective_plans_measure, plans_measure

KEYS=("uav","missile","heading_deg","speed","release_time","delay")


def load_plans(path: Path, key="plans"):
    d=json.loads(path.read_text(encoding="utf-8"))
    return [BombPlan(**{k:p[k] for k in KEYS}) for p in d[key]]


def evaluated(plans, missile, *, collective=False, record_plans=None):
    measure = collective_plans_measure if collective else plans_measure
    value,intervals=measure(
        plans, missile, "full", dt=0.01,
        n_angle=360,
        n_z=11,
    ) if collective else measure(plans,"full",dt=0.006,n_angle=360,n_z=11)
    shown = plans if record_plans is None else record_plans
    return {"duration_seconds":value,"intervals":intervals,"plans":[plan_record(p) for p in shown]}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--project",type=Path,required=True); args=ap.parse_args()
    exp=args.project/"experiments"; res=exp/"results"
    q1raw=json.loads((res/"EXP001-q1-fixed.json").read_text(encoding="utf-8"))
    q1=[BombPlan(**{k:q1raw["plan"][k] for k in KEYS})]
    with (exp/"validation-q2-multistart.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    best=max(rows,key=lambda r:float(r["duration_seconds"]))
    seed_plan=BombPlan("FY1","M1",float(best["heading_deg"]),float(best["speed"]),float(best["release_time"]),float(best["delay"]))
    # Retain the best independently verified basin found in the earlier
    # multistart audit so a later validation rerun cannot accidentally replace
    # it with a slightly weaker seed.
    retained_plan=BombPlan("FY1","M1",5.5044810477650925,139.8396096635797,
                           0.5072440296046989,0.3754750044574293)
    candidates=[seed_plan,retained_plan]
    refinement=[]
    for seed in (20253001,20253002,20253003):
        ps,meta=refine_single(seed_plan,seed,maxiter=55); candidates.extend(ps); refinement.append(meta)
    q2=max(candidates,key=lambda p:plans_measure([p],"full",dt=0.012,n_angle=360,n_z=11)[0])
    q3=load_plans(res/"EXP103-q3-controlled-refinement.json")
    q4audit=json.loads((res/"EXP204-q4-multistart-refinement.json").read_text(encoding="utf-8"))
    q4=[q2]+[BombPlan(**q4audit[u]["plan"]) for u in ("FY2","FY3")]
    q5source=res/"EXP205-q5-collective-audit.json"
    q5=load_plans(q5source if q5source.exists() else res/"EXP203-q5-joint-refinement.json")
    final={"criterion":"strict full cover of deterministic cylinder surface grid",
           "gravity":9.80665,"status":"best found; not a proof of global optimality",
           "Q1":{"M1":evaluated(q1,"M1")},"Q2":{"M1":evaluated([q2],"M1")},
           "Q3":{"M1":evaluated(q3,"M1",collective=True)},
           "Q4":{"M1":evaluated(q4,"M1",collective=True)},"Q5":{}}
    for m in ("M1","M2","M3"):
        final["Q5"][m]=evaluated(
            q5,m,collective=True,record_plans=[p for p in q5 if p.missile==m]
        )
    values=[final["Q5"][m]["duration_seconds"] for m in ("M1","M2","M3")]
    final["Q5"]["objective"]={"sum_seconds":sum(values),"minimum_seconds":min(values)}
    final["selection_evidence"]={"q2_multistart_best_seed":int(best["seed"]),
        "q2_multistart_range":[min(float(r["duration_seconds"]) for r in rows),max(float(r["duration_seconds"]) for r in rows)],
        "q2_additional_refinement":refinement,"q4_fy1_replacement":"Q2 interval is disjoint from FY2/FY3 intervals",
        "q4_refinement":"independent multi-start refinement of FY2 and FY3 components",
        "q5_refinement":"all clouds checked against all missiles with spatial max-min collaboration",
        "q5_excluded":"zero-effect exploratory bomb slots omitted after cross-missile audit"}
    save_json(res/"EXP202-final-solutions.json",final)


if __name__=="__main__": main()
