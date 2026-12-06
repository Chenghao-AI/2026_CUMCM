"""Controlled refinement of independently generated and quarantined candidates.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04. External candidates are never accepted without
re-evaluation by the independent geometry implementation in smoke_geometry.py.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

from optimize_strategies import _plans_objective, plan_record, save_json
from smoke_geometry import BombPlan, G, UAVS, missile_arrival_time, plans_measure


def _clip_bounds(center: float, radius: float, lower: float, upper: float) -> tuple[float, float]:
    return max(lower, center - radius), min(upper, center + radius)


def _single_bounds(p: BombPlan, broad: bool = False) -> list[tuple[float, float]]:
    scale = 2.0 if broad else 1.0
    max_delay = float(np.sqrt(2.0 * UAVS[p.uav][2] / G) * 0.999)
    return [
        _clip_bounds(p.heading_deg, 7.0 * scale, 0.0, 359.999),
        _clip_bounds(p.speed, 15.0 * scale, 70.0, 140.0),
        _clip_bounds(p.release_time, 3.0 * scale, 0.0, missile_arrival_time(p.missile) - 0.1),
        _clip_bounds(p.delay, 2.5 * scale, 0.0, max_delay),
    ]


def _run_de(objective, bounds, x0, seed, maxiter):
    history: list[float] = []

    def callback(x, convergence=None):
        history.append(float(-objective(np.asarray(x))))
        return False

    started = time.perf_counter()
    result = differential_evolution(
        objective,
        bounds,
        x0=np.asarray(x0, dtype=float),
        seed=seed,
        init="sobol",
        popsize=6,
        maxiter=maxiter,
        tol=2e-4,
        atol=2e-4,
        mutation=(0.45, 1.0),
        recombination=0.82,
        polish=True,
        callback=callback,
        workers=1,
        updating="immediate",
    )
    return result, history, time.perf_counter() - started


def refine_single(base: BombPlan, seed: int, maxiter: int = 55) -> tuple[list[BombPlan], dict]:
    def unpack(x):
        return [BombPlan(base.uav, base.missile, float(x[0]), float(x[1]), float(x[2]), float(x[3]))]

    x0 = [base.heading_deg, base.speed, base.release_time, base.delay]
    result, history, runtime = _run_de(lambda x: _plans_objective(unpack(x), base.missile), _single_bounds(base), x0, seed, maxiter)
    plans = unpack(result.x)
    value, intervals = plans_measure(plans, "full", dt=0.012, n_angle=360, n_z=11)
    return plans, {"objective_seconds": value, "intervals": intervals, "history": history,
                   "success": bool(result.success), "message": str(result.message), "nfev": int(result.nfev),
                   "nit": int(result.nit), "runtime_seconds": runtime, "seed": seed}


def refine_same_uav_three(base: list[BombPlan], seed: int, maxiter: int = 65):
    p0 = base[0]
    releases = [p.release_time for p in base]
    gaps = [releases[1] - releases[0] - 1.0, releases[2] - releases[1] - 1.0]
    x0 = [p0.heading_deg, p0.speed, releases[0], gaps[0], gaps[1]] + [p.delay for p in base]
    max_delay = float(np.sqrt(2.0 * UAVS[p0.uav][2] / G) * 0.999)
    bounds = [
        _clip_bounds(x0[0], 4.0, 0.0, 359.999),
        _clip_bounds(x0[1], 10.0, 70.0, 140.0),
        _clip_bounds(x0[2], 1.0, 0.0, 10.0),
        _clip_bounds(x0[3], 1.5, 0.0, 12.0),
        _clip_bounds(x0[4], 1.5, 0.0, 12.0),
    ] + [_clip_bounds(v, 1.5, 0.0, max_delay) for v in x0[5:]]

    def unpack(x):
        r1 = float(x[2]); r2 = r1 + 1.0 + float(x[3]); r3 = r2 + 1.0 + float(x[4])
        return [BombPlan(p0.uav, p0.missile, float(x[0]), float(x[1]), r, float(d))
                for r, d in zip([r1, r2, r3], x[5:8])]

    result, history, runtime = _run_de(lambda x: _plans_objective(unpack(x), p0.missile), bounds, x0, seed, maxiter)
    plans = unpack(result.x)
    value, intervals = plans_measure(plans, "full", dt=0.012, n_angle=360, n_z=11)
    return plans, {"objective_seconds": value, "intervals": intervals, "history": history,
                   "success": bool(result.success), "message": str(result.message), "nfev": int(result.nfev),
                   "nit": int(result.nit), "runtime_seconds": runtime, "seed": seed}


def refine_q4(base: list[BombPlan], seed: int, maxiter: int = 65):
    x0 = np.concatenate([[p.heading_deg, p.speed, p.release_time, p.delay] for p in base])
    bounds = [b for p in base for b in _single_bounds(p)]

    def unpack(x):
        return [BombPlan(p.uav, p.missile, *map(float, x[4*i:4*i+4])) for i, p in enumerate(base)]

    result, history, runtime = _run_de(lambda x: _plans_objective(unpack(x), "M1"), bounds, x0, seed, maxiter)
    plans = unpack(result.x)
    value, intervals = plans_measure(plans, "full", dt=0.012, n_angle=360, n_z=11)
    return plans, {"objective_seconds": value, "intervals": intervals, "history": history,
                   "success": bool(result.success), "message": str(result.message), "nfev": int(result.nfev),
                   "nit": int(result.nit), "runtime_seconds": runtime, "seed": seed}


def refine_q5_m2(base: list[BombPlan], seed: int, maxiter: int = 75):
    fy2 = [p for p in base if p.uav == "FY2"]
    singles = [next(p for p in base if p.uav == u) for u in ("FY3", "FY4")]
    gap = fy2[1].release_time - fy2[0].release_time - 1.0
    x0 = [fy2[0].heading_deg, fy2[0].speed, fy2[0].release_time, gap, fy2[0].delay, fy2[1].delay]
    x0 += [v for p in singles for v in (p.heading_deg, p.speed, p.release_time, p.delay)]
    max_d2 = float(np.sqrt(2.0 * UAVS["FY2"][2] / G) * 0.999)
    bounds = [
        _clip_bounds(x0[0], 6.0, 0.0, 359.999), _clip_bounds(x0[1], 12.0, 70.0, 140.0),
        _clip_bounds(x0[2], 2.5, 0.0, 20.0), _clip_bounds(x0[3], 1.5, 0.0, 10.0),
        _clip_bounds(x0[4], 2.0, 0.0, max_d2), _clip_bounds(x0[5], 2.0, 0.0, max_d2),
    ] + [b for p in singles for b in _single_bounds(p)]

    def unpack(x):
        r1 = float(x[2]); r2 = r1 + 1.0 + float(x[3])
        plans = [BombPlan("FY2", "M2", float(x[0]), float(x[1]), r1, float(x[4])),
                 BombPlan("FY2", "M2", float(x[0]), float(x[1]), r2, float(x[5]))]
        plans.extend(BombPlan(p.uav, "M2", *map(float, x[6+4*i:10+4*i])) for i, p in enumerate(singles))
        return plans

    result, history, runtime = _run_de(lambda x: _plans_objective(unpack(x), "M2"), bounds, x0, seed, maxiter)
    plans = unpack(result.x)
    value, intervals = plans_measure(plans, "full", dt=0.012, n_angle=360, n_z=11)
    return plans, {"objective_seconds": value, "intervals": intervals, "history": history,
                   "success": bool(result.success), "message": str(result.message), "nfev": int(result.nfev),
                   "nit": int(result.nit), "runtime_seconds": runtime, "seed": seed}


def _load_plans(items):
    return [BombPlan(**item) for item in items]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--stage", choices=["q2", "q3", "q4", "q5", "all"], default="all")
    parser.add_argument("--seed", type=int, default=20250941)
    args = parser.parse_args()
    config = json.loads((args.project / "models/configs/external-benchmark-S009.json").read_text(encoding="utf-8"))
    out = args.project / "experiments/results"

    if args.stage in ("q2", "all"):
        q4raw = json.loads((out / "EXP004-q4-three-uavs.json").read_text(encoding="utf-8"))
        base = BombPlan(**{k: q4raw["plans"][0][k] for k in ("uav","missile","heading_deg","speed","release_time","delay")})
        plans, meta = refine_single(base, args.seed)
        save_json(out / "EXP102-q2-refined.json", {"candidate_origin":"independent EXP004 FY1 component", "plans":[plan_record(p) for p in plans], "solver":meta})

    if args.stage in ("q3", "all"):
        plans, meta = refine_same_uav_three(_load_plans(config["q3"]), args.seed + 1)
        save_json(out / "EXP103-q3-controlled-refinement.json", {"candidate_origin":"quarantined S009 then independently refined", "source_commit":config["commit"], "plans":[plan_record(p) for p in plans], "solver":meta})

    if args.stage in ("q4", "all"):
        raw = json.loads((out / "EXP004-q4-three-uavs.json").read_text(encoding="utf-8"))
        base = [BombPlan(**{k: item[k] for k in ("uav","missile","heading_deg","speed","release_time","delay")}) for item in raw["plans"]]
        plans, meta = refine_q4(base, args.seed + 2)
        save_json(out / "EXP104-q4-refined.json", {"candidate_origin":"independent EXP004", "plans":[plan_record(p) for p in plans], "solver":meta})

    if args.stage in ("q5", "all"):
        base = _load_plans(config["q5"])
        m1, meta1 = refine_same_uav_three([p for p in base if p.missile == "M1"], args.seed + 3)
        m2, meta2 = refine_q5_m2([p for p in base if p.missile == "M2"], args.seed + 4)
        m3, meta3 = refine_single(next(p for p in base if p.missile == "M3"), args.seed + 5)
        durations = {"M1":meta1["objective_seconds"], "M2":meta2["objective_seconds"], "M3":meta3["objective_seconds"]}
        plans = m1 + m2 + m3
        save_json(out / "EXP105-q5-controlled-refinement.json", {
            "candidate_origin":"quarantined S009 assignment then independently refined by missile",
            "source_commit":config["commit"], "objective":"lexicographic(sum durations, min duration)",
            "durations":durations, "score":[sum(durations.values()), min(durations.values())],
            "plans":[plan_record(p) for p in plans], "solvers":{"M1":meta1,"M2":meta2,"M3":meta3}})


if __name__ == "__main__":
    main()
