"""Recompute quarantined published candidates under the production evaluator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from run_pipeline import head_forward_metric, optimize_turn_at_min_radius


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    published_like, result = optimize_turn_at_min_radius(2.0, 1.431)
    metric, q_metric = head_forward_metric(published_like, step=0.005)
    q2 = json.loads((project / "experiments/q2-summary.json").read_text(encoding="utf-8"))
    q3 = json.loads((project / "experiments/q3-summary.json").read_text(encoding="utf-8"))
    q4 = json.loads((project / "experiments/q4-summary.json").read_text(encoding="utf-8"))
    q5 = json.loads((project / "experiments/q5-summary.json").read_text(encoding="utf-8"))
    out = {
        "S003_Q2": {"published_s": 412.4739, "ours_s": q2["q"], "difference_s": q2["q"] - 412.4739},
        "S006_Q3": {"published_m": 0.448, "ours_m": q3["pitch_m"], "difference_m": q3["pitch_m"] - 0.448},
        "S003_Q4": {
            "published_m": 11.7915,
            "reconstructed_length_m": published_like.L,
            "reconstructed_radius2_m": published_like.geometry.radius2,
            "production_head_min_signed_ratio": metric,
            "failure_q_m": q_metric,
            "selected_strict_length_m": q4["optimized_length_m"],
        },
        "S003_Q5": {"published_mps": 0.967044, "ours_mps": q5["max_head_speed_mps"], "difference_mps": q5["max_head_speed_mps"] - 0.967044},
    }
    output = project / "experiments/benchmark-discrepancy.json"
    output.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
