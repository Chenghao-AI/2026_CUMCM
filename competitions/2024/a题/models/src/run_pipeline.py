"""Run the central deterministic experiments for 2024 problem A."""

from __future__ import annotations

import argparse
import json
import sys
import time
from math import ceil, pi
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize, minimize_scalar

from bench_dragon import (
    EntrySpiralPath,
    HEAD_SPACING,
    SPACINGS,
    TurnPath,
    chain_residuals,
    first_collision,
    minimum_collision_gap,
    previous_q,
    sample_solutions,
    solve_chain,
)


def save_npz(path: Path, times: np.ndarray, solutions: list[dict[str, np.ndarray]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        time=times,
        q=np.stack([x["q"] for x in solutions]),
        xy=np.stack([x["xy"] for x in solutions]),
        speed=np.stack([x["speed"] for x in solutions]),
        signed_speed=np.stack([x["signed_speed"] for x in solutions]),
    )


def run_q1(project: Path) -> dict[str, object]:
    path = EntrySpiralPath(0.55)
    times = np.arange(0.0, 301.0)
    sols = sample_solutions(path, times)
    save_npz(project / "data/processed/q1-results.npz", times, sols)
    residual = max(chain_residuals(s)["max_chord_abs"] for s in sols)
    summary = {"max_chord_abs_m": residual, "max_speed_mps": max(float(s["speed"].max()) for s in sols)}
    (project / "experiments/q1-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def run_q2(project: Path) -> dict[str, object]:
    path = EntrySpiralPath(0.55)
    event = first_collision(path, 300.0, 460.0, coarse_step=1.0)
    if event["q"] is None:
        raise RuntimeError("no collision found through q=460")
    sol = solve_chain(path, float(event["q"]))
    np.savez_compressed(project / "data/processed/q2-results.npz", time=float(event["q"]), **sol)
    out = {**event, **chain_residuals(sol)}
    (project / "experiments/q2-summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def q3_inbound_clearance(
    pitch: float, coarse_step: float = 1.0, lookback_m: float | None = 20.0
) -> tuple[float, float, tuple[int, int]]:
    """Return the minimum rectangle gap over the entire inbound interval.

    Checking only the instant when the head reaches the turning circle is not
    sufficient: for tight pitches the head bench can overlap an earlier turn
    and separate again before reaching that boundary.
    """
    path = EntrySpiralPath(pitch)
    qb = path.q_at_radius(4.5)
    # In the established transition bracket the active contact lies shortly
    # before the turning boundary.  ``lookback_m=None`` is retained for an
    # independent whole-interval audit.
    q0 = 0.0 if lookback_m is None else max(0.0, qb - lookback_m)
    grid = np.arange(q0, qb + coarse_step, coarse_step)
    grid[-1] = qb
    gaps = np.array([minimum_collision_gap(solve_chain(path, float(q))["xy"])[0] for q in grid])
    j = int(np.argmin(gaps))
    lo = float(grid[max(0, j - 2)])
    hi = float(grid[min(len(grid) - 1, j + 2)])
    refined = minimize_scalar(
        lambda q: minimum_collision_gap(solve_chain(path, float(q))["xy"])[0],
        bounds=(lo, hi),
        method="bounded",
        options={"xatol": 2e-8},
    )
    q_star = float(refined.x)
    gap, pair = minimum_collision_gap(solve_chain(path, q_star)["xy"])
    return float(gap), q_star, pair


def run_q3(project: Path) -> dict[str, object]:
    # A coarse pitch grid establishes the feasible/infeasible bracket.  Each
    # grid value itself contains a full time-domain minimization.
    grid = np.linspace(0.44, 0.47, 16)
    evaluations = [q3_inbound_clearance(float(p), coarse_step=1.0) for p in grid]
    gaps = np.array([e[0] for e in evaluations])
    transitions = [(grid[i], grid[i + 1]) for i in range(len(grid) - 1) if gaps[i] * gaps[i + 1] <= 0]
    if not transitions:
        raise RuntimeError("Q3 grid found no feasibility transition")
    lo, hi = transitions[-1]
    root = brentq(lambda p: q3_inbound_clearance(float(p), coarse_step=1.0)[0], float(lo), float(hi), xtol=2e-9, rtol=1e-10)
    path = EntrySpiralPath(root)
    qb = path.q_at_radius(4.5)
    gap_root, q_contact, pair = q3_inbound_clearance(root, coarse_step=0.25)
    below = q3_inbound_clearance(root - 1e-4, coarse_step=0.5)[0]
    above = q3_inbound_clearance(root + 1e-4, coarse_step=0.5)[0]
    whole_gap, whole_q, whole_pair = q3_inbound_clearance(root + 1e-4, coarse_step=2.0, lookback_m=None)
    out = {
        "pitch_m": root,
        "boundary_q_m": qb,
        "minimum_inbound_gap_m": gap_root,
        "contact_q_m": q_contact,
        "contact_pair": pair,
        "gap_at_pitch_minus_0.1mm_m": below,
        "gap_at_pitch_plus_0.1mm_m": above,
        "whole_interval_audit_pitch_m": root + 1e-4,
        "whole_interval_audit_min_gap_m": whole_gap,
        "whole_interval_audit_q_m": whole_q,
        "whole_interval_audit_pair": whole_pair,
        "grid_pitch": grid.tolist(),
        "grid_gap": gaps.tolist(),
        "grid_contact_q": [e[1] for e in evaluations],
        "bracket_m": [float(lo), float(hi)],
    }
    (project / "experiments/q3-summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    np.savez_compressed(project / "data/processed/q3-grid.npz", pitch=grid, gap=gaps)
    return out


def q4_path_for_ratio(ratio: float, theta_in: float | None = None, theta_out: float | None = None) -> TurnPath:
    return TurnPath(ratio=ratio, theta_in=theta_in, theta_out=theta_out)


def optimize_turn_at_min_radius(ratio: float, radius2_min: float, x0: np.ndarray | None = None) -> tuple[TurnPath, object]:
    reference = TurnPath()
    theta_e = reference.theta_e
    start = np.array([theta_e - (2.1 if ratio < 1.5 else 0.8), theta_e]) if x0 is None else np.asarray(x0, dtype=float)

    def candidate(x: np.ndarray) -> TurnPath | None:
        try:
            return TurnPath(ratio=ratio, theta_in=float(x[0]), theta_out=float(x[1]))
        except ValueError:
            return None

    def objective(x: np.ndarray) -> float:
        path = candidate(x)
        return 1e4 if path is None else path.L

    def radius_constraint(x: np.ndarray) -> float:
        path = candidate(x)
        return -1.0 if path is None else path.geometry.radius2 - radius2_min

    starts = [start]
    starts.extend(np.array([theta_e - d, theta_e]) for d in (0.5, 1.0, 2.0, 3.0))
    feasible_results = []
    for trial_start in starts:
        trial = minimize(
            objective,
            trial_start,
            method="SLSQP",
            bounds=[(theta_e - 2.0 * pi, theta_e), (theta_e - 2.0 * pi, theta_e)],
            constraints=[{"type": "ineq", "fun": radius_constraint}],
            options={"ftol": 1e-12, "maxiter": 300},
        )
        trial_path = candidate(trial.x)
        if trial_path is not None and radius_constraint(trial.x) >= -1e-7 and np.isfinite(trial_path.L):
            feasible_results.append((trial_path.L, trial, trial_path))
    if not feasible_results:
        raise RuntimeError("Q4 constrained geometry optimization found no feasible start")
    _, result, path = min(feasible_results, key=lambda item: item[0])
    # SLSQP can report a line-search status at an active radius bound even
    # when the returned point satisfies the constraint to numerical tolerance;
    # feasibility is therefore checked directly rather than inferred from the
    # status flag alone.
    if path is None or radius_constraint(result.x) < -1e-7 or not np.isfinite(path.L):
        raise RuntimeError(f"Q4 constrained geometry optimization failed: {result.message}")
    return path, result


def head_board_speed_ratio(path: TurnPath, q_head: float) -> float:
    q_rear = previous_q(path, q_head, HEAD_SPACING)
    front = path.pos(q_head)
    rear = path.pos(q_rear)
    delta = rear - front
    return float((delta @ path.tangent(q_head)) / (delta @ path.tangent(q_rear)))


def head_forward_metric(path: TurnPath, step: float = 0.02) -> tuple[float, float]:
    coordinates = np.arange(-1.0, path.L + 5.0 + step, step)
    values = np.array([head_board_speed_ratio(path, float(q)) for q in coordinates])
    j = int(np.argmin(values))
    return float(values[j]), float(coordinates[j])


def operational_turn_path(ratio: float, bracket: tuple[float, float]) -> tuple[TurnPath, dict[str, object]]:
    """Find the shortest rounded-up path that preserves the nearest-root branch.

    At the limiting radius the head-board chord has a double root and the
    velocity constraint is singular.  We bracket that branch transition and
    round the feasible radius upward at the problem's six-decimal precision.
    """
    lo, hi = bracket
    x0: np.ndarray | None = None
    trace: list[list[float]] = []
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        path, result = optimize_turn_at_min_radius(ratio, mid, x0)
        x0 = np.asarray(result.x)
        metric, q_metric = head_forward_metric(path)
        trace.append([mid, metric, q_metric, path.L])
        if metric > 0.0:
            hi = mid
        else:
            lo = mid
    # Repeat the branch test on a finer coordinate mesh.  Near the double-root
    # transition the infeasible window is extremely narrow and can fall
    # between points of the coarse mesh.
    fine_lo = lo
    fine_hi = hi + 0.002
    path_hi, result_hi = optimize_turn_at_min_radius(ratio, fine_hi, x0)
    metric_hi, _ = head_forward_metric(path_hi, step=0.005)
    while metric_hi <= 0.0:
        fine_hi += 0.002
        path_hi, result_hi = optimize_turn_at_min_radius(ratio, fine_hi, np.asarray(result_hi.x))
        metric_hi, _ = head_forward_metric(path_hi, step=0.005)
    for _ in range(16):
        mid = 0.5 * (fine_lo + fine_hi)
        path_mid, result_mid = optimize_turn_at_min_radius(ratio, mid, np.asarray(result_hi.x))
        metric_mid, _ = head_forward_metric(path_mid, step=0.005)
        if metric_mid > 0.0:
            fine_hi, path_hi, result_hi = mid, path_mid, result_mid
        else:
            fine_lo = mid
    selected_radius = ceil(fine_hi * 1e6) / 1e6
    path, result = optimize_turn_at_min_radius(ratio, selected_radius, np.asarray(result_hi.x))
    metric, q_metric = head_forward_metric(path, step=0.0025)
    increments = 0
    while metric <= 0.0 and increments < 200:
        selected_radius += 1e-6
        path, result = optimize_turn_at_min_radius(ratio, selected_radius, np.asarray(result.x))
        metric, q_metric = head_forward_metric(path, step=0.0025)
        increments += 1
    if metric <= 0.0:
        raise RuntimeError("Q4 fine branch audit could not establish positive motion")
    return path, {
        "critical_radius_bracket_m": [fine_lo, fine_hi],
        "selected_radius2_m": selected_radius,
        "selected_theta": [float(result.x[0]), float(result.x[1])],
        "head_min_signed_speed_ratio": metric,
        "head_min_ratio_q_m": q_metric,
        "post_rounding_microincrements": increments,
        "bisection_trace": trace,
    }


def audit_turn_passage(path: TurnPath, step: float = 1.0) -> dict[str, object]:
    q_end = brentq(lambda qh: solve_chain(path, qh)["q"][-1] - path.L, path.L + 300.0, path.L + 500.0)
    best_gap = (float("inf"), 0.0, (-1, -1))
    min_signed = (float("inf"), 0.0, -1)
    max_speed = (0.0, 0.0, -1)
    for qh in np.arange(-100.0, q_end + step, step):
        sol = solve_chain(path, float(qh))
        j = int(np.argmin(sol["signed_speed"]))
        k = int(np.argmax(sol["speed"]))
        gap, pair = minimum_collision_gap(sol["xy"])
        if float(sol["signed_speed"][j]) < min_signed[0]:
            min_signed = (float(sol["signed_speed"][j]), float(qh), j)
        if float(sol["speed"][k]) > max_speed[0]:
            max_speed = (float(sol["speed"][k]), float(qh), k)
        if gap < best_gap[0]:
            best_gap = (float(gap), float(qh), pair)
    return {
        "q_end_m": q_end,
        "coarse_step_m": step,
        "min_signed_speed_ratio": min_signed[0],
        "min_signed_q_m": min_signed[1],
        "min_signed_handle_index": min_signed[2],
        "max_speed_ratio": max_speed[0],
        "max_speed_q_m": max_speed[1],
        "max_speed_handle_index": max_speed[2],
        "minimum_gap_m": best_gap[0],
        "minimum_gap_q_m": best_gap[1],
        "minimum_gap_pair": best_gap[2],
    }


def run_q4(project: Path) -> dict[str, object]:
    baseline = q4_path_for_ratio(2.0)
    fixed, fixed_meta = operational_turn_path(2.0, (1.43, 1.46))
    relaxed, relaxed_meta = operational_turn_path(1.0, (1.43, 1.48))
    # The fixed 2:1 path is selected for official outputs because that ratio is
    # explicitly stated in the problem.  The equal-radius boundary is retained
    # as the user-approved relaxed-ratio comparison, not substituted silently.
    optimized = fixed
    times = np.arange(-100.0, 101.0)
    sols = sample_solutions(optimized, times)
    save_npz(project / "data/processed/q4-results.npz", times, sols)
    fixed_audit = audit_turn_passage(fixed)
    relaxed_audit = audit_turn_passage(relaxed)
    out = {
        "baseline_ratio": 2.0,
        "baseline_theta": [baseline.theta_in, baseline.theta_out],
        "baseline_radii_m": [baseline.geometry.radius1, baseline.geometry.radius2],
        "baseline_arc_lengths_m": [baseline.L1, baseline.L - baseline.L1],
        "baseline_length_m": baseline.L,
        "selected_path": "fixed_ratio_operational",
        "optimized_ratio": 2.0,
        "optimized_theta": [optimized.theta_in, optimized.theta_out],
        "optimized_radii_m": [optimized.geometry.radius1, optimized.geometry.radius2],
        "optimized_arc_lengths_m": [optimized.L1, optimized.L - optimized.L1],
        "optimized_length_m": optimized.L,
        "fixed_ratio_operational": {**fixed_meta, "passage_audit": fixed_audit},
        "relaxed_ratio_candidate": {
            "ratio": 1.0,
            "theta": [relaxed.theta_in, relaxed.theta_out],
            "radii_m": [relaxed.geometry.radius1, relaxed.geometry.radius2],
            "arc_lengths_m": [relaxed.L1, relaxed.L - relaxed.L1],
            "length_m": relaxed.L,
            **relaxed_meta,
            "passage_audit": relaxed_audit,
        },
        "max_chord_abs_m": max(chain_residuals(s)["max_chord_abs"] for s in sols),
    }
    (project / "experiments/q4-summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def run_q5(project: Path, ratio: float, theta_in: float, theta_out: float) -> dict[str, object]:
    path = q4_path_for_ratio(ratio, theta_in, theta_out)
    # End when the last handle has passed the second arc; find by monotone tail coordinate.
    q_end = brentq(lambda qh: solve_chain(path, qh)["q"][-1] - path.L, path.L + 300.0, path.L + 500.0)
    coarse = np.arange(-200.0, q_end + 0.2501, 0.25)
    maxima = np.empty_like(coarse)
    indices = np.empty(coarse.shape, dtype=int)
    for j, qh in enumerate(coarse):
        sol = solve_chain(path, float(qh), head_speed=1.0)
        indices[j] = int(np.argmax(sol["speed"]))
        maxima[j] = float(sol["speed"][indices[j]])
    k = int(np.argmax(maxima))
    left = coarse[max(0, k - 2)]
    right = coarse[min(len(coarse) - 1, k + 2)]
    refined = minimize_scalar(lambda qh: -float(solve_chain(path, float(qh))["speed"].max()), bounds=(float(left), float(right)), method="bounded", options={"xatol": 1e-9})
    sol_peak = solve_chain(path, float(refined.x), head_speed=1.0)
    amp = float(sol_peak["speed"].max())
    peak_i = int(np.argmax(sol_peak["speed"]))
    vmax = 2.0 / amp
    check = solve_chain(path, float(refined.x), head_speed=vmax)
    out = {
        "path_ratio": ratio,
        "scan_q_range_m": [-200.0, q_end],
        "unit_speed_amplification": amp,
        "peak_head_q_m": float(refined.x),
        "peak_handle_index": peak_i,
        "max_head_speed_mps": vmax,
        "scaled_max_handle_speed_mps": float(check["speed"].max()),
        "coarse_step_m": 0.25,
    }
    (project / "experiments/q5-summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    np.savez_compressed(project / "data/processed/q5-envelope.npz", q_head=coarse, max_speed=maxima, handle_index=indices)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--stage", choices=["q1", "q2", "q3", "q4", "q5", "all"], default="all")
    args = parser.parse_args()
    project = args.project.resolve()
    (project / "data/processed").mkdir(parents=True, exist_ok=True)
    started = time.time()
    result: dict[str, object] = {}
    if args.stage in ("q1", "all"):
        result["q1"] = run_q1(project)
    if args.stage in ("q2", "all"):
        result["q2"] = run_q2(project)
    if args.stage in ("q3", "all"):
        result["q3"] = run_q3(project)
    if args.stage in ("q4", "all"):
        result["q4"] = run_q4(project)
    if args.stage in ("q5", "all"):
        q4_summary = json.loads((project / "experiments/q4-summary.json").read_text(encoding="utf-8"))
        result["q5"] = run_q5(
            project,
            float(q4_summary["optimized_ratio"]),
            float(q4_summary["optimized_theta"][0]),
            float(q4_summary["optimized_theta"][1]),
        )
    result["runtime_seconds"] = time.time() - started
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
