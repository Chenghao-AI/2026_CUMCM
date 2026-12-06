"""Use remaining bomb capacity and jointly refine the M3 coverage chain.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04. The script keeps the independently optimized
Q5 headings/speeds fixed and adds only bombs that improve strict coverage.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

from optimize_strategies import plan_record, save_json
from smoke_geometry import BombPlan, G, UAVS, missile_arrival_time, plans_measure, screening_margin


KEYS = ("uav", "missile", "heading_deg", "speed", "release_time", "delay")


def surrogate(plans: list[BombPlan], missile: str) -> float:
    full, _ = plans_measure(plans, "full", dt=0.14, n_angle=36, n_z=3)
    center, _ = plans_measure(plans, "center", dt=0.14, n_angle=36, n_z=3)
    if full > 0:
        return -full - 1e-4 * center
    if center > 0:
        return -1e-3 * center
    margins = []
    for p in plans:
        hi = min(p.detonation_time + 20.0, missile_arrival_time(missile))
        if hi > p.detonation_time:
            margins.append(float(np.min(screening_margin(p, np.linspace(p.detonation_time, hi, 61), "center"))))
    return 1.0 + 1e-3 * max(0.0, min(margins, default=1e6))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20251101)
    args = parser.parse_args()
    results = args.project / "experiments/results"
    base_raw = json.loads((results / "EXP105-q5-controlled-refinement.json").read_text(encoding="utf-8"))
    base = [BombPlan(**{k:p[k] for k in KEYS}) for p in base_raw["plans"]]
    probes = json.loads((results / "EXP106-q5-extra-bomb-probes.json").read_text(encoding="utf-8"))["probes"]
    added = []
    for key in ("FY2-M3", "FY3-M3"):
        item = probes[key]["candidate"]
        added.append(BombPlan(**{k:item[k] for k in KEYS}))

    fy3 = next(p for p in base if p.uav == "FY3")
    existing_m3 = [p for p in base + added if p.missile == "M3"]
    fy3_releases = [p.release_time for p in base + added if p.uav == "FY3"]
    max_delay3 = float(np.sqrt(2.0 * UAVS["FY3"][2] / G) * 0.999)

    def second_objective(x):
        r, d = map(float, x)
        violation = max([1.0-abs(r-r0) for r0 in fy3_releases] + [0.0])
        if violation > 0:
            return 100.0 + violation
        p = BombPlan("FY3", "M3", fy3.heading_deg, fy3.speed, r, d)
        return surrogate(existing_m3 + [p], "M3")

    second = differential_evolution(second_objective, [(0.0, missile_arrival_time("M3")-0.1),(0.0,max_delay3)],
                                    seed=args.seed, init="sobol", popsize=8, maxiter=70,
                                    mutation=(0.45,1.0), recombination=0.82, polish=True, workers=1)
    added.append(BombPlan("FY3", "M3", fy3.heading_deg, fy3.speed, float(second.x[0]), float(second.x[1])))

    m3_seed = [p for p in base + added if p.missile == "M3"]
    x0 = np.array([v for p in m3_seed for v in (p.release_time, p.delay)])
    bounds = []
    for p in m3_seed:
        md = float(np.sqrt(2.0 * UAVS[p.uav][2] / G) * 0.999)
        bounds.extend([(max(0.0,p.release_time-4.0), min(missile_arrival_time("M3")-0.1,p.release_time+4.0)),
                       (max(0.0,p.delay-3.0), min(md,p.delay+3.0))])

    fixed_other_releases = {
        u:[p.release_time for p in base if p.uav == u and p.missile != "M3"] for u in UAVS
    }

    def unpack(x):
        return [BombPlan(p.uav, "M3", p.heading_deg, p.speed, float(x[2*i]), float(x[2*i+1])) for i,p in enumerate(m3_seed)]

    def joint_objective(x):
        plans = unpack(x)
        for uav in UAVS:
            rr = fixed_other_releases[uav] + [p.release_time for p in plans if p.uav == uav]
            if any(abs(a-b) < 1.0 for i,a in enumerate(rr) for b in rr[i+1:]):
                return 100.0 + sum(max(0.0,1.0-abs(a-b)) for i,a in enumerate(rr) for b in rr[i+1:])
        return surrogate(plans, "M3")

    joint = differential_evolution(joint_objective, bounds, x0=x0, seed=args.seed+1, init="sobol", popsize=7,
                                   maxiter=85, mutation=(0.45,1.0), recombination=0.84,
                                   polish=True, workers=1, updating="immediate")
    m3 = unpack(joint.x)
    final_plans = [p for p in base if p.missile != "M3"] + m3
    durations = {}; intervals = {}
    for missile in ("M1","M2","M3"):
        durations[missile], intervals[missile] = plans_measure([p for p in final_plans if p.missile==missile], "full", dt=0.01, n_angle=360, n_z=11)
    save_json(results / "EXP107-q5-augmented.json", {
        "origin":"EXP105 plus positive remaining-capacity probes; joint M3 timing refinement",
        "objective":"lexicographic(sum durations, min duration)", "durations":durations,
        "intervals":intervals, "score":[sum(durations.values()),min(durations.values())],
        "plans":[plan_record(p) for p in final_plans],
        "solver":{"second_probe_success":bool(second.success),"joint_success":bool(joint.success),
                  "joint_message":str(joint.message),"joint_nfev":int(joint.nfev),"seed":args.seed}})


if __name__ == "__main__":
    main()
