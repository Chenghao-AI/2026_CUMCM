"""Independent time-integrator cross-check for Q1 using Radau.

The finite-volume grid, constitutive relation, boundary condition, input
interpolation, and physical parameters are imported unchanged from the
production BDF program.  Only the implicit time integrator is replaced.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp

import program1_q1_constant_coeff as primary


def solve_radau(env, n_nodes: int = primary.N_NODES, t_eval=None):
    r, rm, rp, vol = primary.build_grid(n_nodes)
    n = len(r)
    y0 = np.concatenate([np.full(n, primary.T0), np.full(n, primary.C0)])
    if t_eval is None:
        t_eval = np.arange(0.0, primary.T_END + 1.0, 1.0)
    atol = np.concatenate([
        np.full(n, primary.ATOL_T), np.full(n, primary.ATOL_C)
    ])
    started = time.perf_counter()
    sol = solve_ivp(
        primary.make_rhs(env, r, rm, rp, vol),
        (0.0, primary.T_END),
        y0,
        method="Radau",
        t_eval=t_eval,
        rtol=primary.RTOL,
        atol=atol,
        max_step=primary.MAX_STEP,
        jac_sparsity=primary.jacobian_sparsity(n),
    )
    elapsed = time.perf_counter() - started
    if not sol.success:
        raise RuntimeError(sol.message)
    return r, sol.t, sol.y[:n].T, sol.y[n:].T, sol, elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", type=Path, default=primary.DEFAULT_ENV)
    parser.add_argument("--outdir", type=Path, default=primary.DEFAULT_OUTDIR)
    parser.add_argument("--nodes", type=int, default=primary.N_NODES)
    args = parser.parse_args()
    outdir = args.outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    _, env = primary.load_environment(args.env.resolve())
    r, t, temperature, moisture, sol, elapsed = solve_radau(env, n_nodes=args.nodes)

    with pd.ExcelWriter(outdir / "result1_radau_validation.xlsx", engine="openpyxl") as writer:
        primary.dataframe_for_excel(t, r, temperature).to_excel(
            writer, sheet_name="温度", index=False
        )
        primary.dataframe_for_excel(t, r, moisture).to_excel(
            writer, sheet_name="水分浓度", index=False
        )
        pd.DataFrame({
            "参数": ["径向节点数", "空间步长/m", "时间输出间隔/s", "工作簿径向间隔/cm", "完整场文件"],
            "数值": [args.nodes, primary.R / (args.nodes - 1), 1.0, 0.1, "q1_radau_full_fields_highres.npz"],
        }).to_excel(writer, sheet_name="计算信息", index=False)

    np.savez_compressed(
        outdir / "q1_radau_full_fields_highres.npz",
        time_s=t,
        radius_m=r,
        temperature_C=temperature,
        moisture_kgkg=moisture,
    )

    summary = {
        "status": "completed",
        "question": "Q1",
        "primary_method": "BDF",
        "validation_method": "Radau",
        "shared_model_and_parameters": True,
        "rtol": primary.RTOL,
        "atol_temperature": primary.ATOL_T,
        "atol_moisture": primary.ATOL_C,
        "max_step_s": primary.MAX_STEP,
        "n_nodes": int(args.nodes),
        "dr_m": float(primary.R / (args.nodes - 1)),
        "nfev": int(sol.nfev),
        "njev": int(sol.njev),
        "nlu": int(sol.nlu),
        "wall_time_s": elapsed,
        "terminal_center_temperature_C": float(temperature[-1, 0]),
        "terminal_surface_temperature_C": float(temperature[-1, -1]),
        "terminal_center_moisture": float(moisture[-1, 0]),
        "terminal_surface_moisture": float(moisture[-1, -1]),
    }
    (outdir / "q1_radau_validation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
