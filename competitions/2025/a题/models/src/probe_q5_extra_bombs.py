"""Probe whether unused Q5 bomb capacity can improve the current solution.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04. It fixes each UAV's current heading/speed and
independently optimizes one additional release/delay against every missile.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

from optimize_strategies import plan_record, save_json
from smoke_geometry import BombPlan, G, MISSILES, UAVS, missile_arrival_time, plans_measure, screening_margin


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20251001)
    args = parser.parse_args()
    source = json.loads((args.project / "experiments/results/EXP105-q5-controlled-refinement.json").read_text(encoding="utf-8"))
    base = [BombPlan(**{k: p[k] for k in ("uav","missile","heading_deg","speed","release_time","delay")}) for p in source["plans"]]
    probes = {}
    for ui, uav in enumerate(UAVS):
        own = [p for p in base if p.uav == uav]
        if len(own) >= 3:
            continue
        heading, speed = own[0].heading_deg, own[0].speed
        existing_releases = [p.release_time for p in own]
        for mi, missile in enumerate(MISSILES):
            current = [p for p in base if p.missile == missile]
            baseline_coarse, _ = plans_measure(current, "full", dt=0.035, n_angle=72, n_z=5)
            center_baseline, _ = plans_measure(current, "center", dt=0.16, n_angle=30, n_z=3)
            baseline, _ = plans_measure(current, "full", dt=0.018, n_angle=180, n_z=7)
            max_delay = float(np.sqrt(2.0 * UAVS[uav][2] / G) * 0.999)

            def objective(x):
                release, delay = map(float, x)
                spacing_violation = max([1.0 - abs(release-r) for r in existing_releases] + [0.0])
                p = BombPlan(uav, missile, heading, speed, release, delay)
                if spacing_violation > 0 or p.detonation_time >= missile_arrival_time(missile):
                    return 100.0 + spacing_violation + max(0.0, p.detonation_time-missile_arrival_time(missile))
                value, _ = plans_measure(current + [p], "full", dt=0.16, n_angle=30, n_z=3)
                full_gain = value - baseline_coarse
                if full_gain > 1e-7:
                    return -full_gain
                center_value, _ = plans_measure(current + [p], "center", dt=0.16, n_angle=30, n_z=3)
                center_gain = max(0.0, center_value - center_baseline)
                own_center, _ = plans_measure([p], "center", dt=0.16, n_angle=30, n_z=3)
                if center_gain > 1e-7 or own_center > 1e-7:
                    return -1e-3 * (center_gain + 1e-3 * own_center)
                lo, hi = p.detonation_time, min(p.detonation_time + 20.0, missile_arrival_time(missile))
                if hi <= lo:
                    return 10.0
                margin = float(np.min(screening_margin(p, np.linspace(lo, hi, 51), "center", 30, 3)))
                return 1.0 + max(0.0, margin) * 1e-3

            result = differential_evolution(
                objective, [(0.0, missile_arrival_time(missile)-0.1), (0.02, max_delay)],
                seed=args.seed + ui*10 + mi, init="sobol", popsize=7, maxiter=55,
                mutation=(0.45,1.0), recombination=0.8, polish=True, workers=1,
            )
            candidate = BombPlan(uav, missile, heading, speed, float(result.x[0]), float(result.x[1]))
            final, intervals = plans_measure(current + [candidate], "full", dt=0.018, n_angle=180, n_z=7)
            probes[f"{uav}-{missile}"] = {
                "capacity_remaining_before": 3-len(own), "baseline_seconds": baseline,
                "total_with_candidate_seconds": final, "marginal_seconds": final-baseline,
                "candidate": plan_record(candidate), "combined_intervals": intervals,
                "solver_success": bool(result.success), "message": str(result.message),
                "seed": args.seed + ui*10 + mi,
            }
    save_json(args.project / "experiments/results/EXP106-q5-extra-bomb-probes.json", {"restriction":"Current heading and speed fixed per UAV; one extra bomb optimized independently.", "probes":probes})


if __name__ == "__main__":
    main()
