from __future__ import annotations

import csv
import json
from pathlib import Path


def audit(path: Path, moving: bool) -> dict:
    rows = 0
    violations = 0
    max_positive_increment = 0.0
    min_center_surface_gap = float("inf")
    global_min = float("inf")
    global_max = float("-inf")
    values_checked = 0
    terminal = None
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        for record in reader:
            rows += 1
            values = [float(x) for x in record[1:] if x != ""]
            values_checked += len(values)
            global_min = min(global_min, min(values))
            global_max = max(global_max, max(values))
            increments = [b - a for a, b in zip(values, values[1:])]
            positive = max(increments, default=0.0)
            max_positive_increment = max(max_positive_increment, positive)
            if positive > 1.1e-4:  # accommodates four-decimal output rounding
                violations += 1
            min_center_surface_gap = min(min_center_surface_gap, values[0] - values[-1])
            terminal = {
                "time_s": float(record[0]),
                "center": values[0],
                "surface": values[-1],
                "max_value": max(values),
                "max_at_center": values[0] == max(values),
            }
    return {
        "file": str(path),
        "moving_domain": moving,
        "rows_checked": rows,
        "radial_monotonicity_violations": violations,
        "max_positive_radial_increment": max_positive_increment,
        "minimum_center_surface_gap": min_center_surface_gap,
        "global_min": global_min,
        "global_max": global_max,
        "values_checked": values_checked,
        "terminal": terminal,
    }


def range_audit(path: Path) -> dict:
    count = 0
    low = float("inf")
    high = float("-inf")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        next(reader)
        for record in reader:
            for item in record[1:]:
                if item == "":
                    continue
                value = float(item)
                count += 1
                low = min(low, value)
                high = max(high, value)
    return {"file": str(path), "values_checked": count, "global_min": low, "global_max": high}


def main() -> None:
    project = Path(__file__).resolve().parents[2]
    source = project / "supporting" / "results" / "csv"
    report = {
        "status": "completed",
        "rounding_tolerance": 1.1e-4,
        "q3": audit(source / "result3-moisture.csv", moving=False),
        "q4": audit(source / "result4-moisture.csv", moving=True),
        "export_ranges": {
            name: range_audit(source / name)
            for name in (
                "result1-temperature.csv",
                "result1-moisture.csv",
                "result2-temperature.csv",
                "result2-moisture.csv",
            )
        },
    }
    output = project / "experiments" / "results" / "profile-monotonicity.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
