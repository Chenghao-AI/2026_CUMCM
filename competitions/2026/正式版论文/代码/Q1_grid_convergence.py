"""Q1 径向网格收敛检验：仅保存终止状态，控制内存占用。"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

import program1_q1_constant_coeff as primary


def main() -> None:
    _, env = primary.load_environment(primary.DEFAULT_ENV)
    grids = (1001, 2001, 4001, 8001)
    rows = []
    previous = None
    for n_nodes in grids:
        started = time.perf_counter()
        r, _, temperature, moisture, sol = primary.solve_q1(
            env, n_nodes=n_nodes, t_eval=np.array([primary.T_END])
        )
        row = {
            "n_nodes": n_nodes,
            "dr_m": primary.R / (n_nodes - 1),
            "terminal_center_temperature_C": float(temperature[-1, 0]),
            "terminal_surface_temperature_C": float(temperature[-1, -1]),
            "terminal_center_moisture": float(moisture[-1, 0]),
            "terminal_surface_moisture": float(moisture[-1, -1]),
            "nfev": int(sol.nfev),
            "nlu": int(sol.nlu),
            "wall_time_s": time.perf_counter() - started,
        }
        if previous is not None:
            row["change_from_previous"] = {
                key: abs(row[key] - previous[key])
                for key in (
                    "terminal_center_temperature_C",
                    "terminal_surface_temperature_C",
                    "terminal_center_moisture",
                    "terminal_surface_moisture",
                )
            }
        rows.append(row)
        previous = row
        print(json.dumps(row, ensure_ascii=False))

    output = primary.DEFAULT_OUTDIR / "q1_grid_convergence.json"
    output.write_text(
        json.dumps({"status": "completed", "method": "BDF", "rows": rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"saved: {output}")


if __name__ == "__main__":
    main()
