"""Optimize Q5 with spatially collaborative multi-cloud screening.

The primary objective is the sum of the three missile-wise effective durations,
which follows the official review commentary's UAV--missile allocation model.
The simultaneous duration and minimum missile duration are retained as audit
metrics. Every cloud is evaluated against every missile; the missile label
stored in result3.xlsx is only an intended-task annotation.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

from optimize_strategies import plan_record, save_json
from smoke_geometry import (
    BombPlan,
    G,
    UAVS,
    collective_plans_measure,
    collective_screening_margin,
    interval_measure,
    merge_intervals,
    plans_measure,
    simultaneous_plans_measure,
)

MISSILES = ("M1", "M2", "M3")
UAV_NAMES = ("FY1", "FY2", "FY3", "FY4", "FY5")
KEYS = ("uav", "missile", "heading_deg", "speed", "release_time", "delay")


def intersect_intervals(a, b):
    return merge_intervals(
        (max(x1, y1), min(x2, y2))
        for x1, x2 in a for y1, y2 in b if min(x2, y2) > max(x1, y1)
    )


def strict_score(plans: list[BombPlan], *, high: bool) -> dict:
    unions = {}
    durations = {}
    for missile in MISSILES:
        duration, intervals = collective_plans_measure(
            plans, missile, "full", dt=0.02 if high else 0.05,
            n_angle=180 if high else 72, n_z=7 if high else 5,
        )
        unions[missile] = intervals
        durations[missile] = duration
    common = intersect_intervals(
        intersect_intervals(unions["M1"], unions["M2"]), unions["M3"]
    )
    common_seconds = interval_measure(common)
    return {
        "total_missile_seconds": sum(durations.values()),
        "minimum_missile_seconds": min(durations.values()),
        "simultaneous_seconds": common_seconds,
        "simultaneous_intervals": common,
        "missile_union_seconds": durations,
        "missile_union_intervals": unions,
    }


def load_seed(path: Path) -> list[BombPlan]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    plans = [BombPlan(**{key: row[key] for key in KEYS}) for row in raw["plans"]]
    by_uav = {u: [p for p in plans if p.uav == u] for u in UAV_NAMES}
    # Add unused slots with feasible, widely separated exploratory timings.
    defaults = {
        "FY1": [(0.0, 3.6), (4.0, 5.2), (7.0, 6.0)],
        "FY2": [(5.5, 2.0), (10.0, 3.0), (15.0, 4.0)],
        "FY3": [(18.0, 3.0), (24.0, 0.5), (30.0, 1.0)],
        "FY4": [(12.0, 8.0), (20.0, 4.0), (28.0, 1.0)],
        "FY5": [(12.0, 1.0), (20.0, 2.0), (28.0, 1.0)],
    }
    for uav in UAV_NAMES:
        heading = by_uav[uav][0].heading_deg if by_uav[uav] else 180.0
        speed = by_uav[uav][0].speed if by_uav[uav] else 140.0
        while len(by_uav[uav]) < 3:
            r, d = defaults[uav][len(by_uav[uav])]
            by_uav[uav].append(BombPlan(uav, "M1", heading, speed, r, d))
        by_uav[uav] = sorted(by_uav[uav][:3], key=lambda p: p.release_time)
    return [p for uav in UAV_NAMES for p in by_uav[uav]]


def coarse_masks(plans: list[BombPlan], grid: np.ndarray, n_angle=12, n_z=2):
    return {
        missile: collective_screening_margin(
            plans, missile, grid, "full", n_angle=n_angle, n_z=n_z
        ) <= 0.0
        for missile in MISSILES
    }


def mask_score(masks) -> tuple[int, int, int, int]:
    m1, m2, m3 = (masks[m] for m in MISSILES)
    common = int(np.sum(m1 & m2 & m3))
    pairwise = int(np.sum(m1 & m2) + np.sum(m1 & m3) + np.sum(m2 & m3))
    minimum = min(int(np.sum(m1)), int(np.sum(m2)), int(np.sum(m3)))
    total = int(np.sum(m1) + np.sum(m2) + np.sum(m3))
    return total, minimum, common, pairwise


def refine_block(plans: list[BombPlan], uav: str, seed: int, maxiter: int, dt: float):
    own = sorted([p for p in plans if p.uav == uav], key=lambda p: p.release_time)
    fixed = [p for p in plans if p.uav != uav]
    grid = np.arange(0.0, 60.0 + dt / 2, dt)
    max_delay = float(np.sqrt(2.0 * UAVS[uav][2] / G) * 0.999)

    r = [p.release_time for p in own]
    x0 = np.array([
        own[0].heading_deg, own[0].speed, r[0],
        max(0.0, r[1] - r[0] - 1.0), max(0.0, r[2] - r[1] - 1.0),
        own[0].delay, own[1].delay, own[2].delay,
    ])
    bounds = [
        (0.0, 359.999), (70.0, 140.0), (0.0, 48.0),
        (0.0, 24.0), (0.0, 24.0),
        (0.0, max_delay), (0.0, max_delay), (0.0, max_delay),
    ]

    def unpack(x):
        heading, speed, r1, g1, g2, d1, d2, d3 = map(float, x)
        releases = [r1, r1 + 1.0 + g1, r1 + 2.0 + g1 + g2]
        delays = [d1, d2, d3]
        return [BombPlan(uav, "M1", heading, speed, rr, dd) for rr, dd in zip(releases, delays)]

    def objective(x):
        candidate = unpack(x)
        if any(p.release_time > 59.0 or p.detonation_time > 60.2 for p in candidate):
            return 1.0e9 + sum(max(0.0, p.detonation_time - 60.2) for p in candidate)
        masks = coarse_masks(fixed + candidate, grid, n_angle=8, n_z=2)
        total, minimum, common, pairwise = mask_score(masks)
        return -(1_000_000 * total + 1_000 * minimum + 10 * common + pairwise)

    result = differential_evolution(
        objective, bounds, x0=x0, seed=seed, init="sobol", popsize=3,
        maxiter=maxiter, mutation=(0.45, 1.0), recombination=0.85,
        tol=1e-4, atol=1e-4, polish=False, workers=1, updating="immediate",
    )
    updated = fixed + unpack(result.x)
    masks = coarse_masks(updated, grid)
    return updated, {
        "uav": uav, "seed": seed, "nfev": int(result.nfev),
        "coarse_counts": dict(zip(("total", "minimum", "common", "pairwise"), mask_score(masks))),
        "coarse_dt": dt,
    }


def annotate_tasks(plans: list[BombPlan]) -> list[BombPlan]:
    annotated = []
    for p in plans:
        values = []
        for missile in MISSILES:
            q = BombPlan(p.uav, missile, p.heading_deg, p.speed, p.release_time, p.delay)
            values.append(plans_measure([q], "full", dt=0.04, n_angle=72, n_z=5)[0])
        best_index = int(np.argmax(values))
        if values[best_index] <= 1.0e-7:
            continue
        missile = MISSILES[best_index]
        annotated.append(BombPlan(p.uav, missile, p.heading_deg, p.speed, p.release_time, p.delay))
    return annotated


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20255000)
    parser.add_argument("--cycles", type=int, default=3)
    parser.add_argument("--maxiter", type=int, default=24)
    parser.add_argument("--dt", type=float, default=0.25)
    args = parser.parse_args()
    results = args.project / "experiments/results"
    plans = load_seed(results / "EXP203-q5-joint-refinement.json")
    history = []
    best = strict_score(plans, high=False)
    best_plans = plans
    print(json.dumps({"stage": "seed", **best}, ensure_ascii=False), flush=True)

    for cycle in range(args.cycles):
        for offset, uav in enumerate(UAV_NAMES):
            candidate, meta = refine_block(plans, uav, args.seed + cycle * 100 + offset, args.maxiter, args.dt)
            candidate_score = strict_score(candidate, high=False)
            meta["strict_medium_total_seconds"] = candidate_score["total_missile_seconds"]
            history.append(meta)
            print(json.dumps(meta, ensure_ascii=False), flush=True)
            # Continue coordinate search using the new block even on a medium-grid tie;
            # retain a separate best strict solution for final selection.
            plans = candidate
            if (
                candidate_score["total_missile_seconds"],
                candidate_score["minimum_missile_seconds"],
            ) > (
                best["total_missile_seconds"] + 1e-8,
                best["minimum_missile_seconds"],
            ):
                best, best_plans = candidate_score, candidate

    best_plans = annotate_tasks(best_plans)
    final = strict_score(best_plans, high=True)
    save_json(results / "EXP205-q5-collective-audit.json", {
        "objective": "sum of three missile-wise collaborative screening durations",
        "simultaneous_duration_is_audit_metric": True,
        "spatial_cloud_collaboration": "max over target points after min over active clouds",
        "all_clouds_checked_against_all_missiles": True,
        **final,
        "plans": [plan_record(p) for p in best_plans],
        "history": history,
    })
    print(json.dumps({"stage": "final", **final}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
