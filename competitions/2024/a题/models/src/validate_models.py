"""Independent numerical checks and sensitivity experiments for 2024 A."""

from __future__ import annotations

import argparse
import json
from math import acos
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from shapely.geometry import Polygon

from bench_dragon import (
    END_OVERHANG,
    HALF_LENGTHS,
    N_BOARDS,
    SPACINGS,
    WIDTH,
    EntrySpiralPath,
    TurnPath,
    board_rectangles,
    chain_residuals,
    minimum_collision_gap,
    solve_chain,
)
from run_pipeline import q3_inbound_clearance


def angle_error(a: np.ndarray, b: np.ndarray) -> float:
    return acos(float(np.clip(a @ b, -1.0, 1.0)))


def finite_difference_check() -> dict[str, float]:
    path = EntrySpiralPath(0.55)
    h = 1e-4
    errors = []
    relative = []
    for t in (0.0, 10.0, 60.0, 120.0, 180.0, 240.0, 300.0):
        sm = solve_chain(path, t - h)
        s0 = solve_chain(path, t)
        sp = solve_chain(path, t + h)
        fd = (sp["xy"] - sm["xy"]) / (2.0 * h)
        analytic = s0["signed_speed"][:, None] * s0["tangent"]
        err = np.linalg.norm(fd - analytic, axis=1)
        errors.extend(err.tolist())
        relative.extend((err / np.maximum(np.linalg.norm(analytic, axis=1), 1e-12)).tolist())
    return {
        "h_s": h,
        "max_centered_vector_error_mps": max(errors),
        "max_centered_relative_error": max(relative),
    }


def rectangles_as_polygons(xy: np.ndarray) -> list[Polygon]:
    centers, u, v = board_rectangles(xy)
    polygons = []
    for i in range(N_BOARDS):
        hu, hv = HALF_LENGTHS[i], WIDTH / 2.0
        corners = [
            centers[i] + hu * u[i] + hv * v[i],
            centers[i] + hu * u[i] - hv * v[i],
            centers[i] - hu * u[i] - hv * v[i],
            centers[i] - hu * u[i] + hv * v[i],
        ]
        polygons.append(Polygon(corners))
    return polygons


def shapely_collision(xy: np.ndarray) -> tuple[bool, tuple[int, int] | None, float]:
    polygons = rectangles_as_polygons(xy)
    best = float("inf")
    active = None
    intersects = False
    for i in range(N_BOARDS):
        for j in range(i + 2, N_BOARDS):
            distance = polygons[i].distance(polygons[j])
            if distance < best:
                best, active = distance, (i, j)
            if polygons[i].intersects(polygons[j]):
                intersects = True
                active = (i, j)
                return intersects, active, 0.0
    return intersects, active, best


def q2_checks(project: Path) -> dict[str, object]:
    summary = json.loads((project / "experiments/q2-summary.json").read_text(encoding="utf-8"))
    event = float(summary["q"])
    path = EntrySpiralPath(0.55)
    eps = 1e-4
    before = solve_chain(path, event - eps)
    at = solve_chain(path, event)
    after = solve_chain(path, event + eps)
    g_before = minimum_collision_gap(before["xy"])[0]
    g_at_local = minimum_collision_gap(at["xy"])[0]
    g_at_all = minimum_collision_gap(at["xy"], broadphase=1e9)[0]
    g_after = minimum_collision_gap(after["xy"])[0]
    shp_before = shapely_collision(before["xy"])
    shp_after = shapely_collision(after["xy"])
    margins = {}
    for clearance in (0.0, 0.005, 0.010):
        if clearance == 0.0:
            root = event
        else:
            root = brentq(
                lambda q: minimum_collision_gap(solve_chain(path, float(q))["xy"])[0] - clearance,
                event - 100.0,
                event,
                xtol=1e-10,
                rtol=1e-12,
            )
        margins[f"{clearance:.3f}"] = root
    return {
        "event_q_s": event,
        "epsilon_s": eps,
        "gap_before_m": g_before,
        "gap_at_local_m": g_at_local,
        "gap_at_all_pairs_m": g_at_all,
        "gap_after_m": g_after,
        "shapely_before_intersects": shp_before[0],
        "shapely_after_intersects": shp_after[0],
        "shapely_after_pair": shp_after[1],
        "clearance_event_s": margins,
    }


def q3_sensitivity() -> dict[str, object]:
    results = {}
    for clearance in (0.0, 0.005, 0.010):
        root = brentq(
            lambda p: q3_inbound_clearance(float(p), coarse_step=0.5)[0] - clearance,
            0.44,
            0.47,
            xtol=2e-8,
            rtol=1e-9,
        )
        gap, q_contact, pair = q3_inbound_clearance(root, coarse_step=0.25)
        results[f"{clearance:.3f}"] = {
            "pitch_m": root,
            "raw_min_gap_m": gap,
            "contact_q_m": q_contact,
            "pair": pair,
        }
    return results


def q4_q5_checks(project: Path) -> dict[str, object]:
    q4 = json.loads((project / "experiments/q4-summary.json").read_text(encoding="utf-8"))
    q5 = json.loads((project / "experiments/q5-summary.json").read_text(encoding="utf-8"))
    path = TurnPath(
        ratio=float(q4["optimized_ratio"]),
        theta_in=float(q4["optimized_theta"][0]),
        theta_out=float(q4["optimized_theta"][1]),
    )
    eps = 1e-7
    tangent_errors = {
        "entry_rad": angle_error(path.tangent(-eps), path.tangent(eps)),
        "arc_join_rad": angle_error(path.tangent(path.L1 - eps), path.tangent(path.L1 + eps)),
        "exit_rad": angle_error(path.tangent(path.L - eps), path.tangent(path.L + eps)),
    }
    disk_max = max(float(np.linalg.norm(path.pos(q))) for q in np.linspace(0.0, path.L, 2001))
    peak = float(q5["peak_head_q_m"])
    local_q = np.linspace(peak - 0.05, peak + 0.05, 201)
    local_amp = np.array([solve_chain(path, float(q))["speed"].max() for q in local_q])
    vmax = float(q5["max_head_speed_mps"])
    scaled = solve_chain(path, peak, head_speed=vmax)
    return {
        "tangent_errors": tangent_errors,
        "turn_curve_max_radius_m": disk_max,
        "max_chord_abs_at_peak_m": chain_residuals(scaled)["max_chord_abs"],
        "local_peak_amplification": float(local_amp.max()),
        "local_peak_q_m": float(local_q[int(np.argmax(local_amp))]),
        "reported_amplification": float(q5["unit_speed_amplification"]),
        "scaled_max_speed_mps": float(scaled["speed"].max()),
        "linear_scaling_error_mps": abs(float(scaled["speed"].max()) - 2.0),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    result = {
        "finite_difference": finite_difference_check(),
        "q2": q2_checks(project),
        "q3_clearance_sensitivity": q3_sensitivity(),
        "q4_q5": q4_q5_checks(project),
    }
    output = project / "experiments/validation-metrics.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
