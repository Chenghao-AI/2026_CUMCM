"""BDF cross-check for the Q2/Q3 variable-property finite-volume model."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd

import program2_q2_q3_1600_robin_high_accuracy as primary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", type=Path, default=primary.DEFAULT_ENV)
    parser.add_argument("--outdir", type=Path, default=primary.DEFAULT_OUTDIR)
    parser.add_argument("--n-cells", type=int, default=primary.N_CELLS)
    parser.add_argument("--max-days", type=float, default=35.0)
    args = parser.parse_args()
    outdir = args.outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    _, env = primary.load_environment(args.env.resolve())

    old_method = primary.TIME_METHOD
    primary.TIME_METHOD = "BDF"
    try:
        started = time.perf_counter()
        r2, t2, temperature2, moisture2 = primary.solve_q2(env, args.n_cells)
        q2_elapsed = time.perf_counter() - started
        started = time.perf_counter()
        r3, t3, temperature3, moisture3, dry_time = primary.solve_q3(
            env, args.max_days, args.n_cells
        )
        q3_elapsed = time.perf_counter() - started
    finally:
        primary.TIME_METHOD = old_method

    with pd.ExcelWriter(outdir / "result2_bdf_validation.xlsx", engine="openpyxl") as writer:
        primary.dataframe_for_excel(t2, r2, temperature2).to_excel(
            writer, sheet_name="温度", index=False
        )
        primary.dataframe_for_excel(t2, r2, moisture2).to_excel(
            writer, sheet_name="水分浓度", index=False
        )
    primary.dataframe_for_excel(t3, r3, moisture3).to_excel(
        outdir / "result3_bdf_validation.xlsx", index=False
    )

    summary = {
        "status": "completed",
        "questions": "Q2-Q3",
        "primary_method": "Radau",
        "validation_method": "BDF",
        "shared_model_and_parameters": True,
        "n_cells": args.n_cells,
        "rtol": primary.RTOL,
        "atol_temperature": primary.ATOL_T,
        "atol_moisture": primary.ATOL_C,
        "q2_max_step_s": primary.Q2_MAX_STEP,
        "q3_max_step_s": primary.Q3_MAX_STEP,
        "q2_wall_time_s": q2_elapsed,
        "q3_wall_time_s": q3_elapsed,
        "q3_drying_time_s": float(dry_time),
        "q3_drying_time_h": float(dry_time / 3600.0),
        "q2_terminal_center_temperature_C": float(temperature2[-1, 0]),
        "q2_terminal_surface_temperature_C": float(temperature2[-1, -1]),
        "q2_terminal_center_moisture": float(moisture2[-1, 0]),
        "q2_terminal_surface_moisture": float(moisture2[-1, -1]),
    }
    (outdir / "q23_bdf_validation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
