"""Small deterministic and metamorphic tests for core evaluators."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from bench_dragon import EntrySpiralPath, Path as CurvePath, SPACINGS, minimum_collision_gap, solve_chain


class StraightPath(CurvePath):
    def pos(self, q: float) -> np.ndarray:
        return np.array([q, 0.0])

    def tangent(self, q: float) -> np.ndarray:
        return np.array([1.0, 0.0])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args()
    project = args.project.resolve()
    straight = solve_chain(StraightPath(), 10.0)
    expected_q = 10.0 - np.r_[0.0, np.cumsum(SPACINGS)]
    straight_q_error = float(np.max(np.abs(straight["q"] - expected_q)))
    straight_speed_error = float(np.max(np.abs(straight["speed"] - 1.0)))

    physical = solve_chain(EntrySpiralPath(0.55), 412.0)
    gap, pair = minimum_collision_gap(physical["xy"])
    reflected = physical["xy"].copy()
    reflected[:, 0] *= -1.0
    reflected_gap, reflected_pair = minimum_collision_gap(reflected)
    reflection_gap_error = abs(gap - reflected_gap)

    # Synthetic quantifier example for M05: max over both handles is 2.1,
    # whereas averaging first would incorrectly yield 1.65.
    toy = np.array([[1.2, 2.1]])
    toy_true_max = float(np.max(toy))
    toy_wrong_average = float(np.mean(toy))

    result = {
        "straight_chain_q_error_m": straight_q_error,
        "straight_chain_speed_error_mps": straight_speed_error,
        "reflection_gap_error_m": reflection_gap_error,
        "reflection_pair": pair,
        "reflected_pair": reflected_pair,
        "toy_true_max": toy_true_max,
        "toy_wrong_average": toy_wrong_average,
    }
    assert straight_q_error < 1e-10
    assert straight_speed_error < 1e-12
    assert reflection_gap_error < 1e-12
    assert toy_true_max == 2.1 and toy_wrong_average == 1.65
    output = project / "experiments/synthetic-tests.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
