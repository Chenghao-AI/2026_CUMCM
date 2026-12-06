"""Validation, sensitivity, and reproducibility checks for 2025 problem A.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04. It separates numerical convergence, solver
variation, model-parameter sensitivity, and external benchmark discrepancy.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import smoke_geometry as sg
from optimize_strategies import plan_record, save_json
from refine_candidates import refine_single
from smoke_geometry import (
    BombPlan, collective_plans_measure, collective_screening_margin,
    interval_measure, merge_intervals, missile_arrival_time, plans_measure,
    screening_margin,
)


KEYS = ("uav", "missile", "heading_deg", "speed", "release_time", "delay")


def plans_from(items):
    return [BombPlan(**{k:item[k] for k in KEYS}) for item in items]


def write_csv(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)


def dense_grid_measure(plans: list[BombPlan], missile: str, step=0.01, n_angle=72, n_z=5, collective=False):
    if not plans:
        return 0.0
    lo = min(p.detonation_time for p in plans)
    hi = min(max(p.detonation_time + sg.CLOUD_LIFETIME for p in plans), missile_arrival_time(missile))
    grid = np.arange(lo, hi + step/2, step)
    if collective:
        covered = collective_screening_margin(
            plans, missile, grid, "full", n_angle, n_z
        ) <= 0.0
    else:
        covered = np.zeros(len(grid), dtype=bool)
        for p in plans:
            active = (grid >= p.detonation_time) & (grid <= p.detonation_time + sg.CLOUD_LIFETIME)
            idx = np.flatnonzero(active)
            for block in np.array_split(idx, max(1, int(np.ceil(len(idx)/1500)))):
                if len(block):
                    covered[block] |= screening_margin(p, grid[block], "full", n_angle, n_z) <= 0
    return float(np.sum(covered) * step)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args(); out = args.project / "experiments"; results = out / "results"
    final = json.loads((results/"EXP202-final-solutions.json").read_text(encoding="utf-8"))
    scenarios = {
        q: {m: plans_from(group["plans"]) for m, group in final[q].items() if m in ("M1", "M2", "M3")}
        for q in ("Q1", "Q2", "Q3", "Q4", "Q5")
    }
    q5_unique = {}
    for group in final["Q5"].values():
        if not isinstance(group, dict) or "plans" not in group:
            continue
        for p in plans_from(group["plans"]):
            key = (p.uav,p.heading_deg,p.speed,p.release_time,p.delay)
            q5_unique[key] = p
    scenarios["Q5"] = {m:list(q5_unique.values()) for m in ("M1","M2","M3")}

    def measure(question, plans, missile, criterion="full", **kwargs):
        if question in ("Q3","Q4","Q5"):
            return collective_plans_measure(plans,missile,criterion,**kwargs)
        return plans_measure(plans,criterion,**kwargs)

    # Central high-resolution recomputation, not the optimizer's coarse score.
    central = {}; resolution_rows = []
    resolutions = [(72,5,0.04),(180,7,0.02),(360,11,0.01)]
    for q, groups in scenarios.items():
        central[q] = {}
        for missile, plans in groups.items():
            for na,nz,dt in resolutions:
                value, intervals = measure(q,plans,missile,"full",dt=dt,n_angle=na,n_z=nz)
                resolution_rows.append({"question":q,"missile":missile,"n_angle":na,"n_z":nz,"dt":dt,"duration_seconds":value})
            value, intervals = measure(q,plans,missile,"full",dt=0.01,n_angle=360,n_z=11)
            central[q][missile] = {"duration_seconds":value,"intervals":intervals,"plans":[plan_record(p) for p in plans]}

    criterion_rows = []
    for q, groups in scenarios.items():
        for missile, plans in groups.items():
            for criterion in ("full","p95","p90","center"):
                value,_ = measure(q,plans,missile,criterion,dt=0.02,n_angle=180,n_z=7)
                criterion_rows.append({"question":q,"missile":missile,"criterion":criterion,"duration_seconds":value})

    parameter_rows = []
    original_radius, original_sink, original_life = sg.CLOUD_RADIUS, sg.CLOUD_SINK, sg.CLOUD_LIFETIME
    for parameter, values in (("gravity",[9.8,sg.G]),("cloud_radius",[9.0,10.0,11.0]),
                              ("sink_speed",[2.5,3.0,3.5]),("cloud_lifetime",[18.0,20.0,22.0])):
        for x in values:
            sg.CLOUD_RADIUS, sg.CLOUD_SINK, sg.CLOUD_LIFETIME = original_radius, original_sink, original_life
            if parameter=="cloud_radius": sg.CLOUD_RADIUS=x
            elif parameter=="sink_speed": sg.CLOUD_SINK=x
            elif parameter=="cloud_lifetime": sg.CLOUD_LIFETIME=x
            for q, groups in scenarios.items():
                vals=[]
                for missile, plans in groups.items():
                    val,_=measure(q,plans,missile,"full",dt=0.035,n_angle=120,n_z=5,g=x if parameter=="gravity" else sg.G)
                    vals.append(val)
                    parameter_rows.append({"question":q,"missile":missile,"parameter":parameter,"value":x,"duration_seconds":val})
                if q=="Q5":
                    parameter_rows.append({"question":q,"missile":"TOTAL","parameter":parameter,"value":x,"duration_seconds":sum(vals)})
    sg.CLOUD_RADIUS, sg.CLOUD_SINK, sg.CLOUD_LIFETIME = original_radius, original_sink, original_life

    # Independent fixed-step Boolean integration has different boundary error from root solving.
    cross_rows=[]
    for q, groups in scenarios.items():
        for missile, plans in groups.items():
            root_value,_=measure(q,plans,missile,"full",dt=0.03,n_angle=72,n_z=5)
            dense=dense_grid_measure(plans,missile,collective=q in ("Q3","Q4","Q5"))
            cross_rows.append({"question":q,"missile":missile,"root_seconds":root_value,"dense_grid_seconds":dense,"absolute_difference":abs(root_value-dense)})

    # Ten local multistarts quantify solver variation near the best independent Q2 basin.
    q2base=scenarios["Q2"]["M1"][0]; multistart=[]
    for i in range(10):
        ps,meta=refine_single(q2base,20252000+i,maxiter=28)
        multistart.append({"seed":20252000+i,"duration_seconds":meta["objective_seconds"],"success":meta["success"],
                           "heading_deg":ps[0].heading_deg,"speed":ps[0].speed,"release_time":ps[0].release_time,"delay":ps[0].delay})

    # Constraint audit.
    constraint_rows=[]
    for q,groups in scenarios.items():
        unique={(p.uav,p.heading_deg,p.speed,p.release_time,p.delay):p for ps in groups.values() for p in ps}
        allplans=list(unique.values())
        for i,p in enumerate(allplans,1):
            spacing=min([abs(p.release_time-r.release_time) for r in allplans if r is not p and r.uav==p.uav] or [999.0])
            constraint_rows.append({"question":q,"plan":i,"uav":p.uav,"missile":p.missile,
                "speed_ok":bool(70<=p.speed<=140),"release_ok":bool(p.release_time>=0),"delay_ok":bool(p.delay>=0),
                "detonation_height_ok":bool(sg.detonation_position(p)[2]>=0),
                "before_missile_arrival":bool(p.detonation_time<missile_arrival_time(p.missile)),
                "same_uav_spacing_ok":bool(spacing>=1-1e-9),"minimum_same_uav_spacing":float(spacing)})

    central_q5=[central["Q5"][m]["duration_seconds"] for m in ("M1","M2","M3")]
    central["Q5"]["objective"]={"sum_seconds":sum(central_q5),"minimum_seconds":min(central_q5)}
    central["Q5"]["note"]="All retained clouds were checked against every missile using the spatial max-min collaborative criterion."
    save_json(results/"EXP200-central-solutions.json",central)
    write_csv(out/"validation-resolution.csv",resolution_rows); write_csv(out/"validation-criteria.csv",criterion_rows)
    write_csv(out/"validation-parameters.csv",parameter_rows); write_csv(out/"validation-cross-method.csv",cross_rows)
    write_csv(out/"validation-q2-multistart.csv",multistart); write_csv(out/"validation-constraints.csv",constraint_rows)

    # Timeline figure from high-resolution intervals.
    fig,axes=plt.subplots(5,1,figsize=(10,8),sharex=False)
    colors={"M1":"#2563eb","M2":"#ea580c","M3":"#16a34a"}
    for ax,(q,groups) in zip(axes,central.items()):
        if q=="Q5":
            for row,m in enumerate(("M1","M2","M3")):
                for a,b in groups[m]["intervals"]: ax.broken_barh([(a,b-a)],(row-0.35,0.7),facecolors=colors[m])
            ax.set_yticks([0,1,2],["M1","M2","M3"])
        else:
            for a,b in groups["M1"]["intervals"]: ax.broken_barh([(a,b-a)],(-0.35,0.7),facecolors=colors["M1"])
            ax.set_yticks([0],["M1"])
        ax.set_title(q); ax.set_xlabel("Time (s)"); ax.grid(axis="x",alpha=.25)
    fig.tight_layout(); (args.project/"paper/figures").mkdir(parents=True,exist_ok=True)
    fig.savefig(args.project/"paper/figures/coverage-timelines.png",dpi=220,bbox_inches="tight"); plt.close(fig)

    # Compact machine-readable summary used to generate the prose report.
    summary={"central":central,"resolution":resolution_rows,"criteria":criterion_rows,"parameters":parameter_rows,
             "cross_method":cross_rows,"q2_multistart":multistart,"constraints":constraint_rows,
             "semantic_audit":{"q5_primary":"sum of missile-wise effective durations",
                "multi_cloud_order":"max over target points after min over active clouds",
                "cross_missile_effects":True}}
    save_json(results/"EXP201-validation-summary.json",summary)


if __name__=="__main__": main()
