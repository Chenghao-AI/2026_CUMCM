"""Kinematics and deterministic line-of-sight screening geometry.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04. All equations and outputs require contestant
review before submission.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sin
from typing import Iterable, Literal, Sequence

import numpy as np
from scipy.optimize import brentq

G = 9.80665
MISSILE_SPEED = 300.0
CLOUD_RADIUS = 10.0
CLOUD_SINK = 3.0
CLOUD_LIFETIME = 20.0
TARGET_CENTER_XY = np.array([0.0, 200.0])
TARGET_RADIUS = 7.0
TARGET_HEIGHT = 10.0

MISSILES = {
    "M1": np.array([20000.0, 0.0, 2000.0]),
    "M2": np.array([19000.0, 600.0, 2100.0]),
    "M3": np.array([18000.0, -600.0, 1900.0]),
}

UAVS = {
    "FY1": np.array([17800.0, 0.0, 1800.0]),
    "FY2": np.array([12000.0, 1400.0, 1400.0]),
    "FY3": np.array([6000.0, -3000.0, 700.0]),
    "FY4": np.array([11000.0, 2000.0, 1800.0]),
    "FY5": np.array([13000.0, -2000.0, 1300.0]),
}

Criterion = Literal["full", "p95", "p90", "center"]


@dataclass(frozen=True)
class BombPlan:
    uav: str
    missile: str
    heading_deg: float
    speed: float
    release_time: float
    delay: float

    @property
    def detonation_time(self) -> float:
        return self.release_time + self.delay


def heading_vector(heading_deg: float) -> np.ndarray:
    a = np.deg2rad(heading_deg)
    return np.array([cos(a), sin(a), 0.0])


def missile_arrival_time(missile: str) -> float:
    return float(np.linalg.norm(MISSILES[missile]) / MISSILE_SPEED)


def missile_position(missile: str, t: np.ndarray | float) -> np.ndarray:
    p0 = MISSILES[missile]
    velocity = -MISSILE_SPEED * p0 / np.linalg.norm(p0)
    tt = np.asarray(t, dtype=float)
    return p0 + tt[..., None] * velocity


def uav_position(uav: str, heading_deg: float, speed: float, t: float) -> np.ndarray:
    return UAVS[uav] + speed * t * heading_vector(heading_deg)


def release_position(plan: BombPlan) -> np.ndarray:
    return uav_position(plan.uav, plan.heading_deg, plan.speed, plan.release_time)


def detonation_position(plan: BombPlan, g: float = G) -> np.ndarray:
    p = uav_position(plan.uav, plan.heading_deg, plan.speed, plan.detonation_time)
    p[2] = UAVS[plan.uav][2] - 0.5 * g * plan.delay**2
    return p


def cloud_position(plan: BombPlan, t: np.ndarray | float, g: float = G) -> np.ndarray:
    p = detonation_position(plan, g=g)
    tt = np.asarray(t, dtype=float)
    out = np.broadcast_to(p, tt.shape + (3,)).copy()
    out[..., 2] -= CLOUD_SINK * (tt - plan.detonation_time)
    return out


@lru_cache(maxsize=16)
def target_boundary_points(n_angle: int = 36, n_z: int = 3) -> np.ndarray:
    """Deterministic cylinder boundary grid used for a conservative LOS test."""
    angles = np.linspace(0.0, 2.0 * pi, n_angle, endpoint=False)
    zs = np.linspace(0.0, TARGET_HEIGHT, n_z)
    rings = [
        np.column_stack(
            [
                TARGET_RADIUS * np.cos(angles),
                TARGET_CENTER_XY[1] + TARGET_RADIUS * np.sin(angles),
                np.full(n_angle, z),
            ]
        )
        for z in zs
    ]
    # Perspective projection makes an interior cap ring potentially more
    # restrictive than the circumference, so include deterministic radial
    # rings rather than assuming a boundary-only extremum.
    cap_rings = []
    for z in (0.0, 10.0):
        for frac in (0.35, 0.70):
            rr = TARGET_RADIUS * frac
            cap_rings.append(
                np.column_stack(
                    [rr * np.cos(angles), TARGET_CENTER_XY[1] + rr * np.sin(angles), np.full(n_angle, z)]
                )
            )
    centers = np.array([[0.0, 200.0, 0.0], [0.0, 200.0, 10.0]])
    return np.vstack(rings + cap_rings + [centers])


def _distance_matrix(plan: BombPlan, times: np.ndarray, points: np.ndarray, g: float) -> tuple[np.ndarray, np.ndarray]:
    m = missile_position(plan.missile, times)
    c = cloud_position(plan, times, g=g)
    d = points[None, :, :] - m[:, None, :]
    denom = np.sum(d * d, axis=2)
    u_raw = np.sum((c - m)[:, None, :] * d, axis=2) / denom
    u = np.clip(u_raw, 0.0, 1.0)
    nearest = m[:, None, :] + u[:, :, None] * d
    distances = np.linalg.norm(c[:, None, :] - nearest, axis=2)
    return distances, u_raw


def screening_margin(
    plan: BombPlan,
    times: np.ndarray | float,
    criterion: Criterion = "full",
    n_angle: int = 36,
    n_z: int = 3,
    g: float = G,
) -> np.ndarray:
    scalar = np.ndim(times) == 0
    tt = np.atleast_1d(np.asarray(times, dtype=float))
    if criterion == "center":
        points = np.array([[0.0, 200.0, 5.0]])
    else:
        points = target_boundary_points(n_angle, n_z)
    distances, u_raw = _distance_matrix(plan, tt, points, g)
    point_margin = np.maximum.reduce(
        [distances - CLOUD_RADIUS, -1.0e4 * u_raw, 1.0e4 * (u_raw - 1.0)]
    )
    if criterion == "full":
        margin = np.max(point_margin, axis=1)
    elif criterion == "p95":
        margin = np.quantile(point_margin, 0.95, axis=1)
    elif criterion == "p90":
        margin = np.quantile(point_margin, 0.90, axis=1)
    elif criterion == "center":
        margin = point_margin[:, 0]
    else:
        raise ValueError(f"Unknown criterion: {criterion}")
    return margin[0] if scalar else margin


def plan_is_feasible(plan: BombPlan, g: float = G) -> bool:
    if not (0.0 <= plan.heading_deg < 360.0 and 70.0 <= plan.speed <= 140.0):
        return False
    if plan.release_time < 0.0 or plan.delay < 0.0:
        return False
    if detonation_position(plan, g=g)[2] < 0.0:
        return False
    if plan.detonation_time >= missile_arrival_time(plan.missile):
        return False
    return True


def screening_intervals(
    plan: BombPlan,
    criterion: Criterion = "full",
    dt: float = 0.12,
    n_angle: int = 36,
    n_z: int = 3,
    g: float = G,
) -> list[tuple[float, float]]:
    if not plan_is_feasible(plan, g=g):
        return []
    lo = plan.detonation_time
    hi = min(lo + CLOUD_LIFETIME, missile_arrival_time(plan.missile))
    if hi <= lo:
        return []
    count = max(2, int(np.ceil((hi - lo) / dt)) + 1)
    grid = np.linspace(lo, hi, count)
    vals = screening_margin(plan, grid, criterion, n_angle, n_z, g)
    inside = vals <= 0.0
    intervals: list[tuple[float, float]] = []
    start: float | None = lo if inside[0] else None

    def root(a: float, b: float) -> float:
        fa = float(screening_margin(plan, a, criterion, n_angle, n_z, g))
        fb = float(screening_margin(plan, b, criterion, n_angle, n_z, g))
        if fa == 0.0:
            return a
        if fb == 0.0:
            return b
        return float(brentq(lambda x: screening_margin(plan, x, criterion, n_angle, n_z, g), a, b))

    for i in range(1, len(grid)):
        if inside[i] and not inside[i - 1]:
            start = root(float(grid[i - 1]), float(grid[i]))
        elif not inside[i] and inside[i - 1]:
            end = root(float(grid[i - 1]), float(grid[i]))
            if start is None:
                start = float(grid[i - 1])
            intervals.append((start, end))
            start = None
    if start is not None:
        intervals.append((start, hi))
    return intervals


def merge_intervals(intervals: Iterable[tuple[float, float]], tol: float = 1e-9) -> list[tuple[float, float]]:
    ordered = sorted((float(a), float(b)) for a, b in intervals if b > a)
    merged: list[list[float]] = []
    for a, b in ordered:
        if not merged or a > merged[-1][1] + tol:
            merged.append([a, b])
        else:
            merged[-1][1] = max(merged[-1][1], b)
    return [(a, b) for a, b in merged]


def interval_measure(intervals: Iterable[tuple[float, float]]) -> float:
    return float(sum(b - a for a, b in merge_intervals(intervals)))


def plans_measure(
    plans: Iterable[BombPlan],
    criterion: Criterion = "full",
    dt: float = 0.12,
    n_angle: int = 36,
    n_z: int = 3,
    g: float = G,
) -> tuple[float, list[tuple[float, float]]]:
    intervals: list[tuple[float, float]] = []
    for plan in plans:
        intervals.extend(screening_intervals(plan, criterion, dt, n_angle, n_z, g))
    merged = merge_intervals(intervals)
    return interval_measure(merged), merged


def _plan_operationally_feasible(plan: BombPlan, g: float = G) -> bool:
    """Check launch physics without treating ``plan.missile`` as exclusive.

    The missile field records an intended assignment for reporting and seeding;
    a smoke cloud is nevertheless tested against every incoming missile.
    """
    if not (0.0 <= plan.heading_deg < 360.0 and 70.0 <= plan.speed <= 140.0):
        return False
    if plan.release_time < 0.0 or plan.delay < 0.0:
        return False
    return bool(detonation_position(plan, g=g)[2] >= 0.0)


def collective_screening_margin(
    plans: Sequence[BombPlan],
    missile: str,
    times: np.ndarray | float,
    criterion: Criterion = "full",
    n_angle: int = 36,
    n_z: int = 3,
    g: float = G,
) -> np.ndarray:
    """Margin for spatially collaborative screening by several clouds.

    For every target point the best active cloud is selected first; the worst
    target point is selected afterwards.  Thus different clouds may screen
    different parts of the cylinder at the same instant.  This max--min order
    is not equivalent to the union of intervals in which one cloud alone
    screens the complete target.
    """
    scalar = np.ndim(times) == 0
    tt = np.atleast_1d(np.asarray(times, dtype=float))
    if tt.size > 512:
        chunks = [
            collective_screening_margin(
                plans, missile, tt[i : i + 512], criterion, n_angle, n_z, g
            )
            for i in range(0, tt.size, 512)
        ]
        return np.concatenate(chunks)
    points = (
        np.array([[0.0, 200.0, 5.0]])
        if criterion == "center"
        else target_boundary_points(n_angle, n_z)
    )
    per_cloud: list[np.ndarray] = []
    for source in plans:
        if not _plan_operationally_feasible(source, g=g):
            continue
        plan = BombPlan(
            source.uav, missile, source.heading_deg, source.speed,
            source.release_time, source.delay,
        )
        distances, u_raw = _distance_matrix(plan, tt, points, g)
        margin = np.maximum.reduce(
            [distances - CLOUD_RADIUS, -1.0e4 * u_raw, 1.0e4 * (u_raw - 1.0)]
        )
        active = (
            (tt >= source.detonation_time)
            & (tt <= source.detonation_time + CLOUD_LIFETIME)
            & (tt <= missile_arrival_time(missile))
        )
        margin[~active, :] = np.inf
        per_cloud.append(margin)
    if not per_cloud:
        out = np.full(tt.shape, np.inf)
    else:
        best_cloud_by_point = np.min(np.stack(per_cloud, axis=0), axis=0)
        if criterion == "full":
            out = np.max(best_cloud_by_point, axis=1)
        elif criterion == "p95":
            out = np.quantile(best_cloud_by_point, 0.95, axis=1)
        elif criterion == "p90":
            out = np.quantile(best_cloud_by_point, 0.90, axis=1)
        elif criterion == "center":
            out = best_cloud_by_point[:, 0]
        else:
            raise ValueError(f"Unknown criterion: {criterion}")
    return out[0] if scalar else out


def joint_screening_margin(
    plans: Sequence[BombPlan],
    missiles: Sequence[str],
    times: np.ndarray | float,
    criterion: Criterion = "full",
    n_angle: int = 36,
    n_z: int = 3,
    g: float = G,
) -> np.ndarray:
    """Worst missile margin; nonpositive means every missile is screened."""
    values = [
        collective_screening_margin(plans, m, times, criterion, n_angle, n_z, g)
        for m in missiles
    ]
    return np.max(np.stack(values, axis=0), axis=0)


def _margin_intervals(
    margin_function,
    lo: float,
    hi: float,
    dt: float,
) -> list[tuple[float, float]]:
    if hi <= lo:
        return []
    count = max(2, int(np.ceil((hi - lo) / dt)) + 1)
    grid = np.linspace(lo, hi, count)
    vals = np.asarray(margin_function(grid), dtype=float)
    inside = vals <= 0.0
    intervals: list[tuple[float, float]] = []
    start: float | None = lo if inside[0] else None

    def root(a: float, b: float) -> float:
        fa, fb = float(margin_function(a)), float(margin_function(b))
        if fa == 0.0:
            return a
        if fb == 0.0:
            return b
        return float(brentq(lambda x: float(margin_function(x)), a, b))

    for i in range(1, len(grid)):
        if inside[i] and not inside[i - 1]:
            start = root(float(grid[i - 1]), float(grid[i]))
        elif not inside[i] and inside[i - 1]:
            end = root(float(grid[i - 1]), float(grid[i]))
            intervals.append((float(grid[i - 1]) if start is None else start, end))
            start = None
    if start is not None:
        intervals.append((start, hi))
    return merge_intervals(intervals)


def collective_plans_measure(
    plans: Sequence[BombPlan],
    missile: str,
    criterion: Criterion = "full",
    dt: float = 0.12,
    n_angle: int = 36,
    n_z: int = 3,
    g: float = G,
) -> tuple[float, list[tuple[float, float]]]:
    feasible = [p for p in plans if _plan_operationally_feasible(p, g=g)]
    if not feasible:
        return 0.0, []
    lo = min(p.detonation_time for p in feasible)
    hi = min(
        missile_arrival_time(missile),
        max(p.detonation_time + CLOUD_LIFETIME for p in feasible),
    )
    fn = lambda t: collective_screening_margin(
        feasible, missile, t, criterion, n_angle, n_z, g
    )
    intervals = _margin_intervals(fn, lo, hi, dt)
    return interval_measure(intervals), intervals


def simultaneous_plans_measure(
    plans: Sequence[BombPlan],
    missiles: Sequence[str] = ("M1", "M2", "M3"),
    criterion: Criterion = "full",
    dt: float = 0.12,
    n_angle: int = 36,
    n_z: int = 3,
    g: float = G,
) -> tuple[float, list[tuple[float, float]]]:
    feasible = [p for p in plans if _plan_operationally_feasible(p, g=g)]
    if not feasible:
        return 0.0, []
    lo = min(p.detonation_time for p in feasible)
    hi = min(
        *(missile_arrival_time(m) for m in missiles),
        max(p.detonation_time + CLOUD_LIFETIME for p in feasible),
    )
    fn = lambda t: joint_screening_margin(
        feasible, missiles, t, criterion, n_angle, n_z, g
    )
    intervals = _margin_intervals(fn, lo, hi, dt)
    return interval_measure(intervals), intervals
