from __future__ import annotations

import csv
import json
import math
from pathlib import Path


def estimate(values: list[float]) -> dict:
    coarse, medium, fine = values
    order = math.log((coarse - medium) / (medium - fine), 2.0)
    extrapolated = fine + (fine - medium) / (2.0**order - 1.0)
    return {
        "apparent_order_last_three_grids": order,
        "richardson_extrapolated_h": extrapolated,
        "fine_to_extrapolated_difference_h": abs(fine - extrapolated),
    }


def main() -> None:
    project = Path(__file__).resolve().parents[2]
    source = project / "experiments" / "results" / "grid-convergence.csv"
    with source.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    last_three = rows[-3:]
    report = {
        "status": "completed",
        "grid_ratio": 2,
        "method": "three-grid apparent order and Richardson extrapolation",
        "q3": estimate([float(row["q3_finish_h"]) for row in last_three]),
        "q4": estimate([float(row["q4_finish_h"]) for row in last_three]),
        "caution": "Diagnostic discretization estimate only; not a physical confidence interval.",
    }
    output = project / "experiments" / "results" / "convergence-analysis.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
