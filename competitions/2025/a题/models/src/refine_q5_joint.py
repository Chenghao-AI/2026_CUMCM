"""Jointly refine Q5 UAV-shared headings, speeds, and bomb timings.

The earlier staged search optimized missile groups first and then held shared
UAV trajectories fixed.  This audit pass removes that decomposition bias by
optimizing every used bomb on one UAV together while all other UAV plans are
held fixed, and cycles over the coupled UAVs.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

from optimize_strategies import plan_record, save_json
from smoke_geometry import BombPlan, G, UAVS, missile_arrival_time, plans_measure

KEYS = ("uav", "missile", "heading_deg", "speed", "release_time", "delay")


def load_plans(path: Path) -> list[BombPlan]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [BombPlan(**{key: row[key] for key in KEYS}) for row in raw["plans"]]


def score(plans: list[BombPlan], *, coarse: bool) -> tuple[float, float, dict[str, float]]:
    durations = {}
    for missile in ("M1", "M2", "M3"):
        group = [p for p in plans if p.missile == missile]
        durations[missile] = plans_measure(
            group, "full", dt=0.40 if coarse else 0.008,
            n_angle=12 if coarse else 360, n_z=2 if coarse else 11,
        )[0]
    return sum(durations.values()), min(durations.values()), durations


def refine_uav(plans: list[BombPlan], uav: str, seed: int, maxiter: int) -> tuple[list[BombPlan], dict]:
    own = [p for p in plans if p.uav == uav]
    fixed = [p for p in plans if p.uav != uav]
    if not own:
        return plans, {"uav": uav, "skipped": True}
    x0 = np.array([own[0].heading_deg, own[0].speed] + [v for p in own for v in (p.release_time, p.delay)])
    max_delay = float(np.sqrt(2.0 * UAVS[uav][2] / G) * 0.999)
    bounds = [
        (max(0.0, x0[0] - 12.0), min(359.999, x0[0] + 12.0)),
        (max(70.0, x0[1] - 25.0), min(140.0, x0[1] + 25.0)),
    ]
    for p in own:
        bounds.extend([
            (max(0.0, p.release_time - 4.5), min(missile_arrival_time(p.missile) - 0.1, p.release_time + 4.5)),
            (max(0.0, p.delay - 3.5), min(max_delay, p.delay + 3.5)),
        ])

    def unpack(x: np.ndarray) -> list[BombPlan]:
        heading, speed = map(float, x[:2])
        return [BombPlan(uav, p.missile, heading, speed, float(x[2 + 2*i]), float(x[3 + 2*i]))
                for i, p in enumerate(own)]

    def objective(x: np.ndarray) -> float:
        candidate = unpack(x)
        releases = [p.release_time for p in candidate]
        spacing_deficit = sum(max(0.0, 1.0 - abs(a-b)) for i,a in enumerate(releases) for b in releases[i+1:])
        if spacing_deficit > 0.0:
            return 100.0 + spacing_deficit
        if any(p.detonation_time >= missile_arrival_time(p.missile) for p in candidate):
            return 100.0
        total, minimum, _ = score(fixed + candidate, coarse=True)
        return -(total + 1.0e-4 * minimum)

    result = differential_evolution(
        objective, bounds, x0=x0, seed=seed, init="sobol", popsize=3,
        maxiter=maxiter, mutation=(0.45, 1.0), recombination=0.84,
        tol=2e-4, atol=2e-4, polish=True, workers=1, updating="immediate",
    )
    updated = fixed + unpack(result.x)
    total, minimum, durations = score(updated, coarse=False)
    return updated, {
        "uav": uav, "seed": seed, "success": bool(result.success),
        "message": str(result.message), "nfev": int(result.nfev),
        "total_seconds": total, "minimum_seconds": minimum, "durations": durations,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20254700)
    parser.add_argument("--maxiter", type=int, default=28)
    args = parser.parse_args()
    results = args.project / "experiments" / "results"
    previous = results / "EXP203-q5-joint-refinement.json"
    plans = load_plans(previous if previous.exists() else results / "EXP107-q5-augmented.json")
    history = []
    for offset, uav in enumerate(("FY2", "FY3", "FY5")):
        plans, meta = refine_uav(plans, uav, args.seed + offset, args.maxiter)
        history.append(meta)
        print(json.dumps(meta, ensure_ascii=False), flush=True)
    total, minimum, durations = score(plans, coarse=False)
    save_json(results / "EXP203-q5-joint-refinement.json", {
        "origin": "EXP107 followed by UAV-wise coupled coordinate refinement",
        "objective": "lexicographic(sum durations, min duration)",
        "durations": durations, "score": [total, minimum],
        "plans": [plan_record(p) for p in plans], "history": history,
    })


if __name__ == "__main__":
    main()
