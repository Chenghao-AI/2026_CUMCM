"""Optimization routines for the five smoke-screen subproblems.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04. All outputs require contestant review.
"""

from __future__ import annotations

import itertools
import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Callable

import numpy as np
from scipy.optimize import differential_evolution

from smoke_geometry import (
    BombPlan,
    G,
    MISSILES,
    UAVS,
    detonation_position,
    interval_measure,
    merge_intervals,
    missile_arrival_time,
    plans_measure,
    release_position,
    screening_margin,
    screening_intervals,
)


def _single_plan(x: np.ndarray, uav: str, missile: str) -> BombPlan:
    return BombPlan(uav, missile, float(x[0] % 360.0), float(x[1]), float(x[2]), float(x[3]))


def _single_bounds(uav: str, missile: str) -> list[tuple[float, float]]:
    max_delay = np.sqrt(2.0 * UAVS[uav][2] / G) * 0.999
    return [(0.0, 359.999), (70.0, 140.0), (0.0, missile_arrival_time(missile) - 0.25), (0.0, max_delay)]


def _criterion_objective(plan: BombPlan, criterion: str) -> float:
    """Duration objective with a geometric feasibility surrogate off support."""
    if plan.detonation_time >= missile_arrival_time(plan.missile):
        return 1e3 + plan.detonation_time
    value, _ = plans_measure([plan], criterion=criterion, dt=0.18, n_angle=24, n_z=3)
    if value > 1e-8:
        return -value
    lo = plan.detonation_time
    hi = min(lo + 20.0, missile_arrival_time(plan.missile))
    if hi <= lo:
        return 1e3
    grid = np.linspace(lo, hi, 61)
    margin = float(np.min(screening_margin(plan, grid, criterion, 24, 3)))
    return 1.0 + max(margin, 0.0) * 1e-3


def _full_objective_with_center_surrogate(plan: BombPlan) -> float:
    full = _criterion_objective(plan, "full")
    if full < 0.0:
        return full
    center = _criterion_objective(plan, "center")
    if center < 0.0:
        return 1e-3 * center
    return full + 1e-3 * center


def optimize_single(uav: str, missile: str, seed: int, maxiter: int = 65) -> tuple[BombPlan, dict]:
    history: list[float] = []

    def objective(x: np.ndarray) -> float:
        p = _single_plan(x, uav, missile)
        return _full_objective_with_center_surrogate(p)

    def callback(x, convergence=None):
        history.append(float(-objective(np.asarray(x))))
        return False

    start = time.perf_counter()
    center_result = differential_evolution(
        lambda x: _criterion_objective(_single_plan(x, uav, missile), "center"),
        _single_bounds(uav, missile),
        seed=seed + 7919,
        strategy="best1bin",
        init="sobol",
        popsize=6,
        maxiter=max(30, maxiter // 2),
        tol=5e-4,
        atol=5e-4,
        mutation=(0.5, 1.0),
        recombination=0.75,
        polish=False,
        workers=1,
    )
    result = differential_evolution(
        objective,
        _single_bounds(uav, missile),
        seed=seed,
        strategy="best1bin",
        init="sobol",
        popsize=8,
        maxiter=maxiter,
        tol=2e-4,
        atol=2e-4,
        mutation=(0.5, 1.0),
        recombination=0.75,
        polish=True,
        updating="immediate",
        workers=1,
        callback=callback,
        x0=center_result.x,
    )
    plan = _single_plan(result.x, uav, missile)
    value, intervals = plans_measure([plan], criterion="full", dt=0.025, n_angle=180, n_z=7)
    return plan, {
        "objective_seconds": value,
        "intervals": intervals,
        "success": bool(result.success),
        "message": str(result.message),
        "nfev": int(result.nfev),
        "nit": int(result.nit),
        "runtime_seconds": time.perf_counter() - start,
        "history": history,
        "seed": seed,
        "center_seed": center_result.x.tolist(),
    }


def _multi_plans(x: np.ndarray, uav: str, missile: str, count: int) -> list[BombPlan]:
    heading, speed, first = float(x[0] % 360.0), float(x[1]), float(x[2])
    gaps = [float(v) for v in x[3 : 3 + count - 1]]
    delays = [float(v) for v in x[3 + count - 1 : 3 + count - 1 + count]]
    releases = [first]
    for gap in gaps:
        releases.append(releases[-1] + 1.0 + gap)
    return [BombPlan(uav, missile, heading, speed, r, d) for r, d in zip(releases, delays)]


def _plans_objective(plans: list[BombPlan], missile: str) -> float:
    if any(p.detonation_time >= missile_arrival_time(missile) for p in plans):
        return 1e3 + max(p.detonation_time for p in plans)
    full, _ = plans_measure(plans, criterion="full", dt=0.18, n_angle=24, n_z=3)
    center, _ = plans_measure(plans, criterion="center", dt=0.18, n_angle=24, n_z=3)
    if full > 1e-8:
        # The small center-line term supplies a gradient-like ranking for
        # additional bombs before their strict full-coverage intervals appear.
        return -full - 1e-3 * center
    if center > 1e-8:
        return -1e-3 * center
    return min(_full_objective_with_center_surrogate(p) for p in plans)


def _plans_center_objective(plans: list[BombPlan], missile: str) -> float:
    if any(p.detonation_time >= missile_arrival_time(missile) for p in plans):
        return 1e3 + max(p.detonation_time for p in plans)
    center, _ = plans_measure(plans, criterion="center", dt=0.18, n_angle=24, n_z=3)
    if center > 1e-8:
        return -center
    return min(_criterion_objective(p, "center") for p in plans)


def optimize_multi_same_uav(
    uav: str, missile: str, count: int, seed: int, maxiter: int = 70
) -> tuple[list[BombPlan], dict]:
    max_delay = np.sqrt(2.0 * UAVS[uav][2] / G) * 0.999
    bounds = [(0.0, 359.999), (70.0, 140.0), (0.0, missile_arrival_time(missile) - 2.5)]
    bounds += [(0.0, 12.0)] * (count - 1)
    bounds += [(0.05, max_delay)] * count
    history: list[float] = []

    base_plan, _ = optimize_single(uav, missile, seed + 3571, maxiter=38)
    seed_delays = [min(max_delay * 0.98, base_plan.delay + 4.0 * k) for k in range(count)]
    x0 = np.array([base_plan.heading_deg, base_plan.speed, 0.0] + [0.0] * (count - 1) + seed_delays)

    def objective(x: np.ndarray) -> float:
        plans = _multi_plans(x, uav, missile, count)
        if plans[-1].release_time >= missile_arrival_time(missile):
            return 1e3 + plans[-1].release_time
        return _plans_objective(plans, missile)

    def callback(x, convergence=None):
        history.append(float(-objective(np.asarray(x))))
        return False

    start = time.perf_counter()
    center_result = differential_evolution(
        lambda x: _plans_center_objective(_multi_plans(x, uav, missile, count), missile),
        bounds,
        seed=seed + 104729,
        init="sobol",
        popsize=6,
        maxiter=max(45, maxiter // 2),
        tol=5e-4,
        atol=5e-4,
        mutation=(0.5, 1.0),
        recombination=0.8,
        polish=False,
        workers=1,
        x0=x0,
    )
    result = differential_evolution(
        objective,
        bounds,
        seed=seed,
        init="sobol",
        popsize=7,
        maxiter=maxiter,
        tol=3e-4,
        atol=3e-4,
        mutation=(0.45, 1.0),
        recombination=0.8,
        polish=False,
        callback=callback,
        workers=1,
        x0=center_result.x,
    )
    plans = _multi_plans(result.x, uav, missile, count)
    value, intervals = plans_measure(plans, criterion="full", dt=0.03, n_angle=180, n_z=7)
    return plans, {
        "objective_seconds": value,
        "intervals": intervals,
        "success": bool(result.success),
        "message": str(result.message),
        "nfev": int(result.nfev),
        "nit": int(result.nit),
        "runtime_seconds": time.perf_counter() - start,
        "history": history,
        "seed": seed,
    }


def optimize_multi_uav_single_bomb(uavs: list[str], missile: str, seed: int, maxiter: int = 70):
    bounds = []
    for uav in uavs:
        bounds.extend(_single_bounds(uav, missile))
    history: list[float] = []

    def unpack(x: np.ndarray) -> list[BombPlan]:
        return [_single_plan(x[4 * i : 4 * i + 4], u, missile) for i, u in enumerate(uavs)]

    seed_plans = [optimize_single(u, missile, seed + 101 * (i + 1), maxiter=38)[0] for i, u in enumerate(uavs)]
    x0 = np.concatenate(
        [[p.heading_deg, p.speed, p.release_time, p.delay] for p in seed_plans]
    )

    def objective(x: np.ndarray) -> float:
        plans = unpack(x)
        return _plans_objective(plans, missile)

    def callback(x, convergence=None):
        history.append(float(-objective(np.asarray(x))))
        return False

    start = time.perf_counter()
    center_result = differential_evolution(
        lambda x: _plans_center_objective(unpack(x), missile),
        bounds,
        seed=seed + 104729,
        init="sobol",
        popsize=5,
        maxiter=max(45, maxiter // 2),
        tol=6e-4,
        atol=6e-4,
        mutation=(0.5, 1.0),
        recombination=0.8,
        polish=False,
        workers=1,
        x0=x0,
    )
    result = differential_evolution(
        objective,
        bounds,
        seed=seed,
        init="sobol",
        popsize=6,
        maxiter=maxiter,
        tol=4e-4,
        atol=4e-4,
        mutation=(0.5, 1.0),
        recombination=0.8,
        polish=False,
        callback=callback,
        workers=1,
        x0=center_result.x,
    )
    plans = unpack(result.x)
    value, intervals = plans_measure(plans, criterion="full", dt=0.03, n_angle=180, n_z=7)
    return plans, {
        "objective_seconds": value,
        "intervals": intervals,
        "success": bool(result.success),
        "message": str(result.message),
        "nfev": int(result.nfev),
        "nit": int(result.nit),
        "runtime_seconds": time.perf_counter() - start,
        "history": history,
        "seed": seed,
    }


def plan_record(plan: BombPlan, criterion: str = "full") -> dict:
    rel = release_position(plan)
    det = detonation_position(plan)
    intervals = screening_intervals(plan, criterion=criterion, dt=0.025, n_angle=180, n_z=7)
    return {
        **asdict(plan),
        "detonation_time": plan.detonation_time,
        "release_position": rel.tolist(),
        "detonation_position": det.tolist(),
        "intervals": intervals,
        "individual_duration": interval_measure(intervals),
    }


def fixed_q1() -> dict:
    p = BombPlan("FY1", "M1", 180.0, 120.0, 1.5, 3.6)
    criteria = {}
    for c in ["full", "p95", "p90", "center"]:
        value, intervals = plans_measure([p], criterion=c, dt=0.02, n_angle=360, n_z=11)
        criteria[c] = {"duration": value, "intervals": intervals}
    return {"plan": plan_record(p), "criteria": criteria}


def q5_assignment(pair_solutions: dict[str, dict]) -> dict:
    best = None
    for assignment in itertools.product(MISSILES.keys(), repeat=len(UAVS)):
        by_missile = {m: [] for m in MISSILES}
        for uav, missile in zip(UAVS.keys(), assignment):
            by_missile[missile].extend(pair_solutions[f"{uav}-{missile}"]["plans_obj"])
        durations = {}
        intervals = {}
        for missile, plans in by_missile.items():
            value, merged = plans_measure(plans, criterion="full", dt=0.03, n_angle=180, n_z=7)
            durations[missile] = value
            intervals[missile] = merged
        score = (sum(durations.values()), min(durations.values()))
        if best is None or score > best["score"]:
            best = {
                "score": score,
                "assignment": dict(zip(UAVS.keys(), assignment)),
                "durations": durations,
                "intervals": intervals,
            }
    assert best is not None
    return best


def save_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
