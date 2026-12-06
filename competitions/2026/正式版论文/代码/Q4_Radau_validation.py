"""Radau method-of-lines cross-check for the Q4 moving-boundary model.

This program keeps the moving coordinate, cell-centred finite volumes,
constitutive functions, Robin resistances, physical parameters, interpolated
forcing and event definition of Q4.py.  Only BE/BDF2 time marching is replaced
by an independently assembled Radau integration of the same semi-discrete ODE.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix

import Q4 as primary


RTOL = 5.0e-10
ATOL_Y = 1.0e-12
ATOL_T = 1.0e-10
MAX_STEP = 60.0


def build_forcing(env_path: Path, radius_path: Path):
    env = primary.load_numeric_columns(env_path, 3)
    radius = primary.load_numeric_columns(radius_path, 2)
    radius[:, 1] *= 0.01
    radius[:, 1] = np.minimum.accumulate(radius[:, 1])

    def forcing(t):
        tenv = np.interp(t, env[:, 0], env[:, 1], left=env[0, 1], right=env[-1, 1]) + 273.15
        yenv = np.interp(t, env[:, 0], env[:, 2], left=env[0, 2], right=env[-1, 2])
        rnow = np.interp(t, radius[:, 0], radius[:, 1], left=radius[0, 1], right=radius[-1, 1])
        return float(tenv), float(yenv), float(rnow)

    return forcing


def jacobian_pattern(n):
    pattern = lil_matrix((2 * n, 2 * n), dtype=np.int8)
    for i in range(n):
        for j in range(max(0, i - 1), min(n, i + 2)):
            pattern[i, j] = 1
            pattern[i, n + j] = 1
            pattern[n + i, j] = 1
            pattern[n + i, n + j] = 1
    return pattern.tocsr()


def solve_radau(env_path, radius_path, n, tmax_h):
    forcing = build_forcing(env_path, radius_path)
    xi_faces = np.linspace(0.0, 1.0, n + 1)
    xi_left = xi_faces[:-1]
    xi_right = xi_faces[1:]
    y0 = np.concatenate([np.full(n, primary.Y0), np.full(n, primary.T0K)])
    atol = np.concatenate([np.full(n, ATOL_Y), np.full(n, ATOL_T)])

    def rhs(t, state):
        y = np.maximum(state[:n], 1.0e-10)
        temperature = np.maximum(state[n:], 200.0)
        tenv, yenv, radius = forcing(t)
        dr = radius / n
        volume = math.pi * primary.L_CYL * radius * radius * (xi_right**2 - xi_left**2)
        face_area = 2.0 * math.pi * primary.L_CYL * radius * xi_faces

        diffusivity = 4.2e-4 * np.exp(-0.30 / y) * np.exp(-3850.0 / temperature)
        conductivity = 0.12 + 0.20 * y / (y + 1.0)
        d_face = 2.0 * diffusivity[:-1] * diffusivity[1:] / np.maximum(
            diffusivity[:-1] + diffusivity[1:], 1.0e-300
        )
        k_face = 2.0 * conductivity[:-1] * conductivity[1:] / np.maximum(
            conductivity[:-1] + conductivity[1:], 1.0e-300
        )
        ys, ts, beta_m, beta_h = primary.surface_state(
            float(y[-1]), float(temperature[-1]), radius, n, yenv, tenv
        )

        flux_y = np.zeros(n + 1)
        flux_t = np.zeros(n + 1)
        flux_y[1:n] = face_area[1:n] * d_face * (y[1:] - y[:-1]) / dr
        flux_t[1:n] = face_area[1:n] * k_face * (temperature[1:] - temperature[:-1]) / dr
        flux_y[n] = face_area[n] * beta_m * (yenv - y[-1])
        flux_t[n] = face_area[n] * beta_h * (tenv - temperature[-1])
        dydt = (flux_y[1:] - flux_y[:-1]) / volume
        cv = (760.0 + 90.0 * y) * (1850.0 + 2150.0 * y / (y + 1.0))
        dtdt = (flux_t[1:] - flux_t[:-1]) / (volume * cv)
        return np.concatenate([dydt, dtdt])

    def dry_event(t, state):
        return float(np.max(state[:n]) - primary.Y_TARGET)

    dry_event.terminal = True
    dry_event.direction = -1
    started = time.perf_counter()
    solution = solve_ivp(
        rhs,
        (0.0, tmax_h * 3600.0),
        y0,
        method="Radau",
        events=dry_event,
        dense_output=True,
        jac_sparsity=jacobian_pattern(n),
        rtol=RTOL,
        atol=atol,
        max_step=MAX_STEP,
    )
    elapsed = time.perf_counter() - started
    if not solution.success:
        raise RuntimeError(solution.message)
    if not solution.t_events[0].size:
        raise RuntimeError(f"No drying event within {tmax_h:g} h")
    return solution, forcing, elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", type=Path, default=primary.DEFAULT_ENV)
    parser.add_argument("--radius", type=Path, default=primary.DEFAULT_RADIUS)
    parser.add_argument("--outdir", type=Path, default=primary.DEFAULT_OUTDIR)
    parser.add_argument("--n-cells", type=int, default=1600)
    parser.add_argument("--tmax-h", type=float, default=72.0)
    args = parser.parse_args()
    outdir = args.outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    solution, forcing, elapsed = solve_radau(
        args.env.resolve(), args.radius.resolve(), args.n_cells, args.tmax_h
    )
    dry_time = float(solution.t_events[0][0])
    output_times = np.arange(0.0, math.floor(dry_time / 60.0) * 60.0 + 0.1, 60.0)
    if dry_time - output_times[-1] > 1.0e-8:
        output_times = np.append(output_times, dry_time)
    state = solution.sol(output_times)
    n = args.n_cells
    query_r = np.arange(0.0, 0.0200001, 0.001)
    profiles = np.full((len(output_times), len(query_r)), np.nan)
    surface_values = np.empty(len(output_times))
    radii = np.empty(len(output_times))
    for row, t in enumerate(output_times):
        tenv, yenv, radius = forcing(float(t))
        radii[row] = radius
        y = state[:n, row]
        temperature = state[n:, row]
        ys, _, _, _ = primary.surface_state(
            float(y[-1]), float(temperature[-1]), radius, n, yenv, tenv
        )
        surface_values[row] = ys
        for col, radius_query in enumerate(query_r):
            profiles[row, col] = primary.sample_profile(y, ys, radius, radius_query)

    columns = ["时间/s"] + [f"{value*100:.1f}" for value in query_r]
    frame = pd.DataFrame(np.column_stack([output_times, profiles]), columns=columns)
    frame.to_excel(outdir / "result4_radau_validation.xlsx", index=False)
    end_state = solution.y_events[0][0]
    summary = {
        "status": "completed",
        "question": "Q4",
        "primary_method": "BE/BDF2-Picard-Thomas",
        "validation_method": "Radau method of lines",
        "shared_model_and_parameters": True,
        "n_cells": args.n_cells,
        "rtol": RTOL,
        "atol_moisture": ATOL_Y,
        "atol_temperature": ATOL_T,
        "max_step_s": MAX_STEP,
        "drying_time_s": dry_time,
        "drying_time_h": dry_time / 3600.0,
        "event_residual": float(np.max(end_state[:n]) - primary.Y_TARGET),
        "nfev": int(solution.nfev),
        "njev": int(solution.njev),
        "nlu": int(solution.nlu),
        "wall_time_s": elapsed,
        "radius_at_end_cm": forcing(dry_time)[2] * 100.0,
    }
    (outdir / "q4_radau_validation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
