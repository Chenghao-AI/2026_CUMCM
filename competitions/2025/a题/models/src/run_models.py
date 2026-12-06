"""Run registered central experiments for 2025 CUMCM problem A.

This program and code were completed with assistance from OpenAI Codex,
GPT-5, OpenAI, on 2026-09-04. All outputs require contestant review.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from optimize_strategies import (
    fixed_q1,
    optimize_multi_same_uav,
    optimize_multi_uav_single_bomb,
    optimize_single,
    plan_record,
    q5_assignment,
    save_json,
)
from smoke_geometry import MISSILES, UAVS


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20250904)
    parser.add_argument("--stage", choices=["q1", "q2", "q3", "q4", "q5", "all"], default="all")
    args = parser.parse_args()
    out = args.project / "experiments" / "results"
    out.mkdir(parents=True, exist_ok=True)

    if args.stage in ("q1", "all"):
        save_json(out / "EXP001-q1-fixed.json", fixed_q1())

    if args.stage in ("q2", "all"):
        plan, meta = optimize_single("FY1", "M1", args.seed, maxiter=80)
        save_json(out / "EXP002-q2-optimum.json", {"plan": plan_record(plan), "solver": meta})

    if args.stage in ("q3", "all"):
        plans, meta = optimize_multi_same_uav("FY1", "M1", 3, args.seed + 1, maxiter=85)
        save_json(out / "EXP003-q3-three-bombs.json", {"plans": [plan_record(p) for p in plans], "solver": meta})

    if args.stage in ("q4", "all"):
        plans, meta = optimize_multi_uav_single_bomb(["FY1", "FY2", "FY3"], "M1", args.seed + 2, maxiter=85)
        save_json(out / "EXP004-q4-three-uavs.json", {"plans": [plan_record(p) for p in plans], "solver": meta})

    if args.stage in ("q5", "all"):
        pair_solutions = {}
        serializable = {}
        for ui, uav in enumerate(UAVS):
            for mi, missile in enumerate(MISSILES):
                plans, meta = optimize_multi_same_uav(
                    uav, missile, 3, args.seed + 100 + ui * 10 + mi, maxiter=50
                )
                key = f"{uav}-{missile}"
                pair_solutions[key] = {"plans_obj": plans, "solver": meta}
                serializable[key] = {"plans": [plan_record(p) for p in plans], "solver": meta}
        best = q5_assignment(pair_solutions)
        selected = []
        for uav, missile in best["assignment"].items():
            selected.extend(pair_solutions[f"{uav}-{missile}"]["plans_obj"])
        save_json(
            out / "EXP005-q5-pair-library.json",
            serializable,
        )
        save_json(
            out / "EXP006-q5-assignment.json",
            {
                "assignment": best["assignment"],
                "durations": best["durations"],
                "intervals": best["intervals"],
                "score": list(best["score"]),
                "plans": [plan_record(p) for p in selected],
                "restriction": "Each UAV is assigned to one missile; all three bombs share its optimized heading and speed.",
            },
        )


if __name__ == "__main__":
    main()

