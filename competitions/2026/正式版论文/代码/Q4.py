"""Q4: moving-boundary heat/moisture model translated from ``最新版.jl``.

The numerical route is kept equivalent to the Julia source:

* fixed material coordinate ``xi=r/R(t)`` and cell-centred finite volumes;
* Backward Euler for the first step and BDF2 afterwards;
* Picard iteration for nonlinear properties and Robin surface states;
* harmonic face coefficients and a Thomas tridiagonal solver;
* first-passage interpolation for ``max(Y)<=0.15``;
* the same 400/800/1600-cell and time-step convergence study.

Numba compiles the time-marching kernel so the 1600-cell, one-second run is
practical in Python without changing the mathematics.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
import numpy as np
import pandas as pd
from numba import njit

# Windows competition-workspace plotting defaults.  Put a CJK-capable font
# first so Chinese labels remain visible in the exported 300 dpi figures.
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


SCRIPT_DIR = Path(__file__).resolve().parent
YEAR_DIR = SCRIPT_DIR.parent
WORKSPACE_ROOT = YEAR_DIR.parents[1]
DEFAULT_ENV = WORKSPACE_ROOT / "题目" / "附件" / "附件1.xlsx"
DEFAULT_RADIUS = WORKSPACE_ROOT / "题目" / "附件" / "附件2.xlsx"
DEFAULT_OUTDIR = YEAR_DIR / "result"

L_CYL = 0.25
H_CONV = 25.0
HM_CONV = 8.0e-7
Y0 = 2.55
T0K = 28.0 + 273.15
Y_TARGET = 0.15
SAVE_DT = 60.0
PICARD_TOL = 5.0e-12
PICARD_MAXITER = 60


def load_numeric_columns(path: Path, count: int) -> np.ndarray:
    frame = pd.read_excel(path).iloc[:, :count].copy()
    for column in frame.columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    values = frame.dropna().to_numpy(float)
    if values.shape[0] < 2:
        raise ValueError(f"{path}中的有效数值行不足")
    values = values[np.argsort(values[:, 0])]
    _, indices = np.unique(values[:, 0], return_index=True)
    return values[np.sort(indices)]


def prepare_forcing(env_path: Path, radius_path: Path, tmax_s: float, dt_s: float):
    env = load_numeric_columns(env_path, 3)
    radius = load_numeric_columns(radius_path, 2)
    radius[:, 1] *= 0.01
    radius[:, 1] = np.minimum.accumulate(radius[:, 1])
    steps = int(math.floor(tmax_s / dt_s + 1.0e-12))
    times = np.arange(steps + 1, dtype=float) * dt_s
    env_tk = np.interp(times, env[:, 0], env[:, 1], left=env[0, 1], right=env[-1, 1]) + 273.15
    env_y = np.interp(times, env[:, 0], env[:, 2], left=env[0, 2], right=env[-1, 2])
    radii = np.interp(times, radius[:, 0], radius[:, 1], left=radius[0, 1], right=radius[-1, 1])
    return times, env_tk, env_y, radii


@njit(cache=True)
def rho_eq(y):
    return 760.0 + 90.0 * y


@njit(cache=True)
def cp_fun(y):
    return 1850.0 + 2150.0 * y / (y + 1.0)


@njit(cache=True)
def k_fun(y):
    return 0.12 + 0.20 * y / (y + 1.0)


@njit(cache=True)
def d_fun(y, tk):
    ys = max(y, 1.0e-10)
    ts = max(tk, 200.0)
    return 4.2e-4 * math.exp(-0.30 / ys) * math.exp(-3850.0 / ts)


@njit(cache=True)
def cveff(y):
    return rho_eq(y) * cp_fun(y)


@njit(cache=True)
def hmean(a, b):
    total = a + b
    return 2.0 * a * b / total if total > 0.0 else 0.0


@njit(cache=True)
def surface_state(yc, tc, radius, n, yenv, tenv):
    delta = radius / (2.0 * n)
    ys = yc
    ts = tc
    for _ in range(20):
        ks = k_fun(ys)
        beta_h = 1.0 / (delta / ks + 1.0 / H_CONV)
        ts2 = tc + (delta / ks) * beta_h * (tenv - tc)
        ds = d_fun(ys, ts2)
        beta_m = 1.0 / (delta / ds + 1.0 / HM_CONV)
        ys2 = yc + (delta / ds) * beta_m * (yenv - yc)
        if abs(ys2 - ys) < 1.0e-13 and abs(ts2 - ts) < 1.0e-10:
            ys = ys2
            ts = ts2
            break
        ys = ys2
        ts = ts2
    ds = d_fun(ys, ts)
    ks = k_fun(ys)
    beta_m = 1.0 / (delta / ds + 1.0 / HM_CONV)
    beta_h = 1.0 / (delta / ks + 1.0 / H_CONV)
    return ys, ts, beta_m, beta_h


@njit(cache=True)
def thomas_solve(x, dl, diagonal, du, rhs, cpv, dpv):
    n = diagonal.size
    cpv[0] = du[0] / diagonal[0] if n > 1 else 0.0
    dpv[0] = rhs[0] / diagonal[0]
    for i in range(1, n):
        den = diagonal[i] - dl[i] * cpv[i - 1]
        if abs(den) < np.finfo(np.float64).eps:
            raise ValueError("Thomas solver encountered a near-singular pivot")
        cpv[i] = du[i] / den if i < n - 1 else 0.0
        dpv[i] = (rhs[i] - dl[i] * dpv[i - 1]) / den
    x[n - 1] = dpv[n - 1]
    for i in range(n - 2, -1, -1):
        x[i] = dpv[i] - cpv[i] * x[i + 1]


@njit(cache=True)
def solve_step(
    ynext,
    tnext,
    ycur,
    tcur,
    yprev,
    tprev,
    radius,
    tenv,
    yenv,
    dt,
    first_step,
    old_y,
    old_t,
    coeff,
    dl,
    diagonal,
    du,
    rhs,
    cpv,
    dpv,
):
    n = ycur.size
    ynext[:] = ycur
    tnext[:] = tcur
    pi_l = math.pi * L_CYL
    dr = radius / n
    fac = 1.0 if first_step else 1.5
    last_ys = ynext[-1]
    last_ts = tnext[-1]

    for iteration in range(1, PICARD_MAXITER + 1):
        old_y[:] = ynext
        old_t[:] = tnext

        for i in range(n):
            coeff[i] = d_fun(ynext[i], tnext[i])
        last_ys, last_ts, beta_m, _ = surface_state(
            ynext[-1], tnext[-1], radius, n, yenv, tenv
        )
        for i in range(n):
            xi_l = i / n
            xi_r = (i + 1) / n
            volume = pi_l * radius * radius * (xi_r * xi_r - xi_l * xi_l)
            g_l = 0.0
            g_r = 0.0
            if i > 0:
                area = 2.0 * pi_l * radius * xi_l
                g_l = area * hmean(coeff[i - 1], coeff[i]) / dr
            if i < n - 1:
                area = 2.0 * pi_l * radius * xi_r
                g_r = area * hmean(coeff[i], coeff[i + 1]) / dr
            else:
                g_r = 2.0 * pi_l * radius * beta_m
            dl[i] = -dt * g_l / volume if i > 0 else 0.0
            du[i] = -dt * g_r / volume if i < n - 1 else 0.0
            diagonal[i] = fac + dt * (g_l + g_r) / volume
            rhs[i] = ycur[i] if first_step else 2.0 * ycur[i] - 0.5 * yprev[i]
            if i == n - 1:
                rhs[i] += dt * g_r / volume * yenv
        thomas_solve(ynext, dl, diagonal, du, rhs, cpv, dpv)

        for i in range(n):
            coeff[i] = k_fun(ynext[i])
        last_ys, last_ts, _, beta_h = surface_state(
            ynext[-1], tnext[-1], radius, n, yenv, tenv
        )
        for i in range(n):
            xi_l = i / n
            xi_r = (i + 1) / n
            volume = pi_l * radius * radius * (xi_r * xi_r - xi_l * xi_l)
            cv = cveff(ynext[i])
            g_l = 0.0
            g_r = 0.0
            if i > 0:
                area = 2.0 * pi_l * radius * xi_l
                g_l = area * hmean(coeff[i - 1], coeff[i]) / dr
            if i < n - 1:
                area = 2.0 * pi_l * radius * xi_r
                g_r = area * hmean(coeff[i], coeff[i + 1]) / dr
            else:
                g_r = 2.0 * pi_l * radius * beta_h
            dl[i] = -dt * g_l if i > 0 else 0.0
            du[i] = -dt * g_r if i < n - 1 else 0.0
            diagonal[i] = fac * volume * cv + dt * (g_l + g_r)
            history = tcur[i] if first_step else 2.0 * tcur[i] - 0.5 * tprev[i]
            rhs[i] = volume * cv * history
            if i == n - 1:
                rhs[i] += dt * g_r * tenv
        thomas_solve(tnext, dl, diagonal, du, rhs, cpv, dpv)

        error = 0.0
        for i in range(n):
            error = max(error, abs(ynext[i] - old_y[i]) / (1.0e-8 + abs(ynext[i])))
            error = max(error, abs(tnext[i] - old_t[i]) / (1.0e-6 + abs(tnext[i])))
        if error < PICARD_TOL:
            return iteration, last_ys, last_ts, True
    return PICARD_MAXITER, last_ys, last_ts, False


@njit(cache=True)
def sample_profile(profile, surface_value, radius, query_r):
    n = profile.size
    if query_r > radius + 1.0e-12:
        return np.nan
    dr = radius / n
    if query_r <= 0.0:
        return (9.0 * profile[0] - profile[1]) / 8.0 if n >= 2 else profile[0]
    r_first = 0.5 * dr
    r_last = radius - 0.5 * dr
    if query_r < r_first:
        c0 = (9.0 * profile[0] - profile[1]) / 8.0
        b = (profile[1] - profile[0]) / ((1.5 * dr) ** 2 - (0.5 * dr) ** 2)
        return c0 + b * query_r * query_r
    if query_r >= r_last:
        alpha = (query_r - r_last) / (radius - r_last)
        return (1.0 - alpha) * profile[-1] + alpha * surface_value
    coordinate = query_r / dr - 0.5
    left = min(max(int(math.floor(coordinate)), 0), n - 2)
    r_left = (left + 0.5) * dr
    alpha = (query_r - r_left) / dr
    return (1.0 - alpha) * profile[left] + alpha * profile[left + 1]


@njit(cache=True)
def simulate_core(n, dt, times, env_tk, env_y, radii, save_dt, target_r, viz_r):
    steps = times.size - 1
    save_every = int(round(save_dt / dt))
    if abs(save_every * dt - save_dt) > 1.0e-9:
        raise ValueError("SAVE_DT must be an integer multiple of dt")
    max_saves = steps // save_every + 2

    yprev = np.full(n, Y0)
    tprev = np.full(n, T0K)
    ycur = np.full(n, Y0)
    tcur = np.full(n, T0K)
    ynext = np.full(n, Y0)
    tnext = np.full(n, T0K)
    old_y = np.empty(n)
    old_t = np.empty(n)
    coeff = np.empty(n)
    dl = np.empty(n)
    diagonal = np.empty(n)
    du = np.empty(n)
    rhs = np.empty(n)
    cpv = np.empty(n)
    dpv = np.empty(n)

    out_t = np.empty(max_saves)
    out_r = np.empty(max_saves)
    out_max_y = np.empty(max_saves)
    out_center_y = np.empty(max_saves)
    out_surface_y = np.empty(max_saves)
    out_center_t = np.empty(max_saves)
    out_surface_t = np.empty(max_saves)
    out_max_t = np.empty(max_saves)
    out_iter = np.empty(max_saves, dtype=np.int64)
    profiles_y = np.full((max_saves, target_r.size), np.nan)
    viz_y = np.full((max_saves, viz_r.size), np.nan, dtype=np.float32)
    viz_t = np.full((max_saves, viz_r.size), np.nan, dtype=np.float32)

    def save_state(index, step_time, radius, ys, ts, iterations, yv, tv):
        out_t[index] = step_time
        out_r[index] = radius
        out_max_y[index] = np.max(yv)
        out_center_y[index] = yv[0]
        out_surface_y[index] = ys
        out_center_t[index] = tv[0]
        out_surface_t[index] = ts
        out_max_t[index] = np.max(tv)
        out_iter[index] = iterations
        for j in range(target_r.size):
            profiles_y[index, j] = sample_profile(yv, ys, radius, target_r[j])
        for j in range(viz_r.size):
            viz_y[index, j] = sample_profile(yv, ys, radius, viz_r[j])
            viz_t[index, j] = sample_profile(tv, ts, radius, viz_r[j])

    nsave = 1
    save_state(0, 0.0, radii[0], Y0, T0K, 0, ycur, tcur)
    previous_max = Y0
    dry_time = np.nan
    end_y = ycur.copy()
    end_t = tcur.copy()
    end_r = radii[0]
    end_ys = Y0
    end_ts = T0K
    peak_internal_t = T0K
    peak_env_t = env_tk[0]
    nonconverged_steps = 0
    max_picard_iterations = 0

    for step in range(1, steps + 1):
        iterations, ys, ts, converged = solve_step(
            ynext,
            tnext,
            ycur,
            tcur,
            yprev,
            tprev,
            radii[step],
            env_tk[step],
            env_y[step],
            dt,
            step == 1,
            old_y,
            old_t,
            coeff,
            dl,
            diagonal,
            du,
            rhs,
            cpv,
            dpv,
        )
        max_picard_iterations = max(max_picard_iterations, iterations)
        if not converged:
            nonconverged_steps += 1
        current_max = np.max(ynext)
        peak_internal_t = max(peak_internal_t, np.max(tnext), ts)
        peak_env_t = max(peak_env_t, env_tk[step])

        if np.isnan(dry_time) and current_max <= Y_TARGET:
            denominator = previous_max - current_max
            fraction = (previous_max - Y_TARGET) / denominator if denominator > 0.0 else 1.0
            dry_time = times[step - 1] + fraction * dt
            end_r = radii[step - 1] + fraction * (radii[step] - radii[step - 1])
            for i in range(n):
                end_y[i] = (1.0 - fraction) * ycur[i] + fraction * ynext[i]
                end_t[i] = (1.0 - fraction) * tcur[i] + fraction * tnext[i]
            dry_tenv = env_tk[step - 1] + fraction * (env_tk[step] - env_tk[step - 1])
            dry_yenv = env_y[step - 1] + fraction * (env_y[step] - env_y[step - 1])
            end_ys, end_ts, _, _ = surface_state(
                end_y[-1], end_t[-1], end_r, n, dry_yenv, dry_tenv
            )
        previous_max = current_max

        if step % save_every == 0:
            save_state(nsave, times[step], radii[step], ys, ts, iterations, ynext, tnext)
            nsave += 1

        temporary = yprev
        yprev = ycur
        ycur = ynext
        ynext = temporary
        temporary = tprev
        tprev = tcur
        tcur = tnext
        tnext = temporary

        if not np.isnan(dry_time):
            break

    return (
        dry_time,
        end_y,
        end_t,
        end_r,
        end_ys,
        end_ts,
        out_t[:nsave],
        out_r[:nsave],
        out_max_y[:nsave],
        out_center_y[:nsave],
        out_surface_y[:nsave],
        out_center_t[:nsave],
        out_surface_t[:nsave],
        out_max_t[:nsave],
        out_iter[:nsave],
        profiles_y[:nsave],
        viz_y[:nsave],
        viz_t[:nsave],
        peak_internal_t,
        peak_env_t,
        nonconverged_steps,
        max_picard_iterations,
    )


def run_case(env_path, radius_path, n, dt, tmax_h, save_dt=SAVE_DT, full_profiles=True):
    tmax_s = tmax_h * 3600.0
    times, env_tk, env_y, radii = prepare_forcing(env_path, radius_path, tmax_s, dt)
    target_r = np.arange(0.0, 0.0200001, 0.001) if full_profiles else np.array([0.0, 0.02])
    viz_r = np.linspace(0.0, float(radii[0]), 201) if full_profiles else np.array([0.0, float(radii[0])])
    started = time.perf_counter()
    raw = simulate_core(n, dt, times, env_tk, env_y, radii, save_dt, target_r, viz_r)
    elapsed = time.perf_counter() - started
    if not np.isfinite(raw[0]):
        raise RuntimeError(f"在{tmax_h:g} h内没有达到max(Y)<=0.15")
    keys = [
        "dry_time",
        "end_y",
        "end_t",
        "end_r",
        "end_ys",
        "end_ts",
        "out_t",
        "out_r",
        "out_max_y",
        "out_center_y",
        "out_surface_y",
        "out_center_t",
        "out_surface_t",
        "out_max_t",
        "out_iter",
        "profiles_y",
        "viz_y",
        "viz_t",
        "peak_internal_t",
        "peak_env_t",
        "nonconverged_steps",
        "max_picard_iterations",
    ]
    result = dict(zip(keys, raw))
    result.update({"n": n, "dt": dt, "target_r": target_r, "viz_r": viz_r, "wall_time_s": elapsed})
    return result


def sample_end_profile(solution, query_r):
    return sample_profile(
        solution["end_y"], solution["end_ys"], solution["end_r"], float(query_r)
    )


def write_heatmaps(outdir: Path, solution):
    time_h = solution["out_t"] / 3600.0
    radial_cm = solution["viz_r"] * 100.0
    radius_cm = solution["out_r"] * 100.0
    for stem, values, label, cmap in (
        ("q4_moisture_time_radius_heatmap", solution["viz_y"], "Y / (kg/kg)", "viridis"),
        ("q4_temperature_time_radius_heatmap", solution["viz_t"] - 273.15, "T / °C", "plasma"),
    ):
        fig, ax = plt.subplots(figsize=(9.2, 5.8))
        mesh = ax.pcolormesh(time_h, radial_cm, values.T, shading="auto", cmap=cmap)
        ax.plot(time_h, radius_cm, color="black", linewidth=1.8, label="表面半径 $R(t)$")
        ax.set_xlabel("时间 / h")
        ax.set_ylabel("距轴心距离 / cm")
        ax.set_title("问题四移动边界下的" + ("水分场" if "moisture" in stem else "温度场"))
        ax.legend(loc="upper right")
        fig.colorbar(mesh, ax=ax, label=label)
        # Reserve an explicit title margin; without it, some Windows CJK font
        # metrics can make the temperature-panel title touch the canvas edge.
        fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.955))
        fig.savefig(outdir / f"{stem}.png", dpi=300)
        plt.close(fig)


def write_animation(outdir: Path, solution, max_frames=120, grid_n=161, fps=10):
    time_h = solution["out_t"] / 3600.0
    radius_cm = solution["out_r"] * 100.0
    radial_cm = solution["viz_r"] * 100.0
    y_profiles = solution["viz_y"]
    t_profiles = solution["viz_t"] - 273.15
    indices = np.unique(np.linspace(0, len(time_h) - 1, min(max_frames, len(time_h))).round().astype(int))
    extent = float(radial_cm[-1])
    xy = np.linspace(-extent, extent, grid_n)
    xx, yy = np.meshgrid(xy, xy)
    rr = np.hypot(xx, yy)
    y_min, y_max = np.nanmin(y_profiles), np.nanmax(y_profiles)
    t_min, t_max = np.nanmin(t_profiles), np.nanmax(t_profiles)
    density = (radius_cm[0] / radius_cm) ** 2
    d_min, d_max = float(np.min(density)), float(np.max(density))

    def disk(profile, r_now):
        output = np.full(rr.shape, np.nan)
        mask = rr <= r_now
        finite = np.isfinite(profile)
        output[mask] = np.interp(rr[mask], radial_cm[finite], profile[finite])
        return output

    first = indices[0]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.5), constrained_layout=True)
    images = [
        axes[0].imshow(disk(y_profiles[first], radius_cm[first]), origin="lower", extent=[-extent, extent] * 2, vmin=y_min, vmax=y_max, cmap="viridis"),
        axes[1].imshow(disk(t_profiles[first], radius_cm[first]), origin="lower", extent=[-extent, extent] * 2, vmin=t_min, vmax=t_max, cmap="plasma"),
        axes[2].imshow(disk(np.full_like(radial_cm, density[first]), radius_cm[first]), origin="lower", extent=[-extent, extent] * 2, vmin=d_min, vmax=d_max, cmap="magma"),
    ]
    titles = ["水分", "温度", "干物质密度比"]
    for ax, title in zip(axes, titles):
        ax.set_aspect("equal")
        ax.set_xlabel("x / cm")
        ax.set_ylabel("y / cm")
        ax.set_title(title)
    fig.colorbar(images[0], ax=axes[0], shrink=0.82, label="Y / (kg/kg)")
    fig.colorbar(images[1], ax=axes[1], shrink=0.82, label="T / °C")
    fig.colorbar(images[2], ax=axes[2], shrink=0.82, label=r"$\rho_d/\rho_{d,0}$")
    heading = fig.suptitle("")

    def update(frame):
        index = indices[frame]
        images[0].set_data(disk(y_profiles[index], radius_cm[index]))
        images[1].set_data(disk(t_profiles[index], radius_cm[index]))
        images[2].set_data(disk(np.full_like(radial_cm, density[index]), radius_cm[index]))
        heading.set_text(f"移动边界热质耦合场：t={time_h[index]:.2f} h, R={radius_cm[index]:.3f} cm")
        return (*images, heading)

    animation = FuncAnimation(fig, update, frames=len(indices), blit=False)
    output = outdir / "q4_coupled_shrinking_disk.gif"
    animation.save(output, writer=PillowWriter(fps=fps), dpi=90)
    plt.close(fig)
    return output


def write_outputs(outdir: Path, solution):
    outdir.mkdir(parents=True, exist_ok=True)
    columns = ["时间/s"] + [f"{value:.1f}" for value in solution["target_r"] * 100.0]
    result = pd.DataFrame(
        np.column_stack([solution["out_t"], solution["profiles_y"]]), columns=columns
    )
    result["药材表面半径/cm"] = solution["out_r"] * 100.0
    result["药材表面水分浓度"] = solution["out_surface_y"]
    for name in ("result4.xlsx", "result4_effective_heat_capacity.xlsx"):
        with pd.ExcelWriter(outdir / name, engine="openpyxl") as writer:
            result.to_excel(writer, sheet_name="水分浓度", index=False)

    radius_dot = np.gradient(solution["out_r"], solution["out_t"], edge_order=1)
    diagnostics = pd.DataFrame(
        {
            "时间/s": solution["out_t"],
            "时间/h": solution["out_t"] / 3600.0,
            "R/cm": solution["out_r"] * 100.0,
            "dRdt/(cm/s)": radius_dot * 100.0,
            "div_v/(1/s)": 2.0 * radius_dot / solution["out_r"],
            "rho_d/rho_d0": (solution["out_r"][0] / solution["out_r"]) ** 2,
            "maxY": solution["out_max_y"],
            "centerY": solution["out_center_y"],
            "surfaceY": solution["out_surface_y"],
            "centerT/°C": solution["out_center_t"] - 273.15,
            "surfaceT/°C": solution["out_surface_t"] - 273.15,
            "maxT/°C": solution["out_max_t"] - 273.15,
            "Picard迭代": solution["out_iter"],
        }
    )
    diagnostics.to_csv(outdir / "q4_effective_heat_capacity_diagnostics.csv", index=False, encoding="utf-8-sig")

    summary_rows = []
    for hour in np.arange(6.0, math.floor(solution["dry_time"] / 21600.0) * 6.0 + 0.1, 6.0):
        index = int(np.argmin(np.abs(solution["out_t"] - 3600.0 * hour)))
        summary_rows.append(
            [
                hour,
                100.0 * solution["out_r"][index],
                *solution["profiles_y"][index, [0, 5, 10, 15, 20]],
                solution["out_surface_y"][index],
                solution["out_center_t"][index] - 273.15,
                solution["out_surface_t"][index] - 273.15,
                solution["out_max_y"][index],
            ]
        )
    end_values = [sample_end_profile(solution, r) for r in (0.0, 0.005, 0.010, 0.015, 0.020)]
    summary_rows.append(
        [
            solution["dry_time"] / 3600.0,
            100.0 * solution["end_r"],
            *end_values,
            solution["end_ys"],
            solution["end_t"][0] - 273.15,
            solution["end_ts"] - 273.15,
            float(np.max(solution["end_y"])),
        ]
    )
    summary = pd.DataFrame(
        summary_rows,
        columns=[
            "时间/h",
            "表面半径/cm",
            "0.0cm",
            "0.5cm",
            "1.0cm",
            "1.5cm",
            "2.0cm",
            "表面水分",
            "中心温度/°C",
            "表面温度/°C",
            "maxY",
        ],
    )
    summary.to_csv(outdir / "table6_effective_heat_capacity.csv", index=False, encoding="utf-8-sig")

    end_radii = [r for r in solution["target_r"] if r <= solution["end_r"] + 1.0e-12]
    if not end_radii or abs(end_radii[-1] - solution["end_r"]) > 1.0e-12:
        end_radii.append(float(solution["end_r"]))
    end_profile = pd.DataFrame(
        {
            "r/cm": np.asarray(end_radii) * 100.0,
            "Y": [sample_end_profile(solution, r) for r in end_radii],
            "T/°C": [
                sample_profile(solution["end_t"], solution["end_ts"], solution["end_r"], float(r)) - 273.15
                for r in end_radii
            ],
        }
    )
    end_profile.to_csv(outdir / "end_profile_effective_heat_capacity.csv", index=False, encoding="utf-8-sig")

    text = (
        "model = Cveff(Y) * DT/Dt = div(k grad T), no compression-heating term\n"
        "D_formula = 4.2e-4 * exp(-0.30/Y) * exp(-3850/T)\n"
        f"drying_time_s = {solution['dry_time']:.6f}\n"
        f"drying_time_h = {solution['dry_time']/3600.0:.9f}\n"
        f"radius_at_end_cm = {100.0*solution['end_r']:.9f}\n"
        f"center_Y_at_end = {solution['end_y'][0]:.9f}\n"
        f"surface_Y_at_end = {solution['end_ys']:.9f}\n"
        f"center_T_at_end_C = {solution['end_t'][0]-273.15:.9f}\n"
        f"surface_T_at_end_C = {solution['end_ts']-273.15:.9f}\n"
        f"peak_internal_temperature_C = {solution['peak_internal_t']-273.15:.9f}\n"
        f"peak_environment_temperature_C = {solution['peak_env_t']-273.15:.9f}\n"
        f"internal_minus_environment_peak_K = {solution['peak_internal_t']-solution['peak_env_t']:.12e}\n"
    )
    (outdir / "drying_time_effective_heat_capacity.txt").write_text(text, encoding="utf-8")
    write_heatmaps(outdir, solution)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--radius", type=Path, default=DEFAULT_RADIUS)
    parser.add_argument("--outdir", type=Path, default=DEFAULT_OUTDIR)
    parser.add_argument("--n-cells", type=int, default=1600)
    parser.add_argument("--dt", type=float, default=0.5)
    parser.add_argument("--tmax-h", type=float, default=72.0)
    parser.add_argument("--skip-convergence", action="store_true")
    parser.add_argument("--make-animation", action="store_true")
    args = parser.parse_args()

    outdir = args.outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    print(f"Q4 moving-boundary solve: N={args.n_cells}, dt={args.dt:g} s", flush=True)
    solution = run_case(args.env.resolve(), args.radius.resolve(), args.n_cells, args.dt, args.tmax_h)
    write_outputs(outdir, solution)
    animation_path = None
    if args.make_animation:
        animation_path = write_animation(outdir, solution)

    convergence_rows = []
    if not args.skip_convergence:
        cases = ((400, 10.0), (800, 5.0), (1600, 2.0), (1600, 1.0), (args.n_cells, args.dt))
        seen = set()
        for n, dt in cases:
            key = (int(n), float(dt))
            if key in seen:
                continue
            seen.add(key)
            if n == args.n_cells and abs(dt - args.dt) < 1.0e-12:
                case = solution
            else:
                print(f"convergence case N={n}, dt={dt:g} s", flush=True)
                case = run_case(
                    args.env.resolve(), args.radius.resolve(), n, dt, args.tmax_h,
                    save_dt=max(SAVE_DT, dt), full_profiles=False
                )
            convergence_rows.append(
                {
                    "N": n,
                    "dt_s": dt,
                    "drying_h": case["dry_time"] / 3600.0,
                    "delta_to_main_s": case["dry_time"] - solution["dry_time"],
                    "wall_time_s": case["wall_time_s"],
                    "nonconverged_steps": int(case["nonconverged_steps"]),
                    "max_picard_iterations": int(case["max_picard_iterations"]),
                }
            )
        pd.DataFrame(convergence_rows).to_csv(
            outdir / "convergence_effective_heat_capacity.csv", index=False, encoding="utf-8-sig"
        )

    summary = {
        "status": "completed",
        "source_translation": "最新版.jl",
        "algorithm": "moving-coordinate FVM + BE/BDF2 + Picard + Thomas",
        "n_cells": args.n_cells,
        "dt_s": args.dt,
        "drying_time_s": solution["dry_time"],
        "drying_time_h": solution["dry_time"] / 3600.0,
        "radius_at_end_cm": solution["end_r"] * 100.0,
        "event_residual": float(np.max(solution["end_y"]) - Y_TARGET),
        "peak_temperature_overshoot_k": solution["peak_internal_t"] - solution["peak_env_t"],
        "nonconverged_steps": int(solution["nonconverged_steps"]),
        "max_picard_iterations": int(solution["max_picard_iterations"]),
        "main_wall_time_s": solution["wall_time_s"],
        "convergence_cases": convergence_rows,
        "animation": None if animation_path is None else str(animation_path),
    }
    (outdir / "q4_run_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
