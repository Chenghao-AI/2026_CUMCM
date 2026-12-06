"""汇总三组主算法/替代算法的交叉验证结果并生成数值包络。"""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]   # 支撑材料代码包根 release/code（本文件位于其下 04_cross_validation/）
RESULT = ROOT / "results"                    # 与各主程序/验证程序的统一输出目录一致


def read_json(name: str) -> dict:
    with (RESULT / name).open("r", encoding="utf-8") as f:
        return json.load(f)


def record(question, metric, unit, primary_method, primary, validation_method, validation):
    lower, upper = sorted((float(primary), float(validation)))
    absolute = abs(float(primary) - float(validation))
    scale = max(abs(float(primary)), abs(float(validation)))
    return {
        "question": question,
        "metric": metric,
        "unit": unit,
        "primary_method": primary_method,
        "primary_value": float(primary),
        "validation_method": validation_method,
        "validation_value": float(validation),
        "lower_bound": lower,
        "upper_bound": upper,
        "absolute_difference": absolute,
        "relative_difference_percent": 0.0 if scale == 0 else 100.0 * absolute / scale,
        "range_type": "cross-method numerical envelope (not a confidence interval)",
    }


def main() -> None:
    q1 = read_json("q1_bdf_run_summary.json")
    q1v = read_json("q1_radau_validation_summary.json")
    q23 = read_json("q23_radau_run_summary.json")
    q23v = read_json("q23_bdf_validation_summary.json")
    q4 = read_json("q4_run_summary.json")
    q4v = read_json("q4_radau_validation_summary.json")

    rows = [
        record("Q1", "terminal_center_temperature", "degC", "BDF", q1["terminal_center_temperature_C"], "Radau", q1v["terminal_center_temperature_C"]),
        record("Q1", "terminal_surface_temperature", "degC", "BDF", q1["terminal_surface_temperature_C"], "Radau", q1v["terminal_surface_temperature_C"]),
        record("Q1", "terminal_center_moisture", "kg/kg", "BDF", q1["terminal_center_moisture"], "Radau", q1v["terminal_center_moisture"]),
        record("Q1", "terminal_surface_moisture", "kg/kg", "BDF", q1["terminal_surface_moisture"], "Radau", q1v["terminal_surface_moisture"]),
        record("Q2", "terminal_center_temperature", "degC", "Radau", q23["q2_terminal_center_temperature_C"], "BDF", q23v["q2_terminal_center_temperature_C"]),
        record("Q2", "terminal_surface_temperature", "degC", "Radau", q23["q2_terminal_surface_temperature_C"], "BDF", q23v["q2_terminal_surface_temperature_C"]),
        record("Q2", "terminal_center_moisture", "kg/kg", "Radau", q23["q2_terminal_center_moisture"], "BDF", q23v["q2_terminal_center_moisture"]),
        record("Q2", "terminal_surface_moisture", "kg/kg", "Radau", q23["q2_terminal_surface_moisture"], "BDF", q23v["q2_terminal_surface_moisture"]),
        record("Q3", "drying_time", "h", "Radau", q23["q3_drying_time_h"], "BDF", q23v["q3_drying_time_h"]),
        record("Q4", "drying_time", "h", "BE/BDF2-Picard-Thomas", q4["drying_time_h"], "Radau method of lines", q4v["drying_time_h"]),
    ]

    csv_path = RESULT / "algorithm_cross_validation.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "status": "completed",
        "comparison_scope": "same equations, parameters, spatial grids and event definitions; time algorithms differ",
        "range_interpretation": "The min-max interval is a cross-method numerical envelope, not a statistical confidence interval or rigorous error bound.",
        "rows": rows,
    }
    with (RESULT / "algorithm_cross_validation.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
