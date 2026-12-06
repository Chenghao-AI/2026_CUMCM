#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""问题4：局部失水驱动的非均匀径向收缩。

在初始材料坐标 a 上采用

    dr/da = 1 - beta(t) * (C0 - C(a,t)),
    beta(t) = (R0 - Robs(t)) / integral_0^R0 (C0-C) da,

从而 r(0,t)=0、r(R0,t)=Robs(t)。每个材料环层的干物质量固定，
水分方程按材料控制体积离散；热方程保留用户 Julia 程序的有效体积热容口径。
附件1、附件2只读，结果写入 results/q4_moisture_strain/。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.animation import FuncAnimation, PillowWriter
from scipy.linalg import solve_banded


R0 = 0.02
L_CYL = 0.25
C0 = 2.55
T0_K = 28.0 + 273.15
H = 25.0
HM = 8.0e-7
C_TARGET = 0.15
SAVE_DT = 60.0
VIZ_GRID_N = 121
VIZ_MAX_FRAMES = 120
VIZ_FPS = 10


def rho_eq(c):
    return 760.0 + 90.0 * np.asarray(c)


def rho_d_appendix(c):
    return rho_eq(c) / (1.0 + np.asarray(c))


def cp(c):
    c = np.asarray(c)
    return 1850.0 + 2150.0 * c / (1.0 + c)


def conductivity(c):
    c = np.asarray(c)
    return 0.12 + 0.20 * c / (1.0 + c)


def diffusivity(c, t_k):
    c = np.maximum(np.asarray(c), 1.0e-10)
    t_k = np.maximum(np.asarray(t_k), 200.0)
    return 4.2e-4 * np.exp(-0.30 / c) * np.exp(-3850.0 / t_k)


def harmonic(a, b):
    return 2.0 * a * b / np.maximum(a + b, 1.0e-300)


def tridiagonal(lower, diag, upper, rhs):
    ab = np.zeros((3, len(diag)))
    ab[0, 1:] = upper
    ab[1] = diag
    ab[2, :-1] = lower
    return solve_banded((1, 1), ab, rhs, overwrite_ab=True, overwrite_b=False)


def load_inputs(problem: Path):
    env = pd.read_excel(problem / "附件1.xlsx").iloc[:, :3]
    env.columns = ["time_s", "temperature_c", "moisture"]
    env = env.apply(pd.to_numeric, errors="coerce").dropna().sort_values("time_s")
    rad = pd.read_excel(problem / "附件2.xlsx").iloc[:, :2]
    rad.columns = ["time_s", "radius_cm"]
    rad = rad.apply(pd.to_numeric, errors="coerce").dropna().sort_values("time_s")
    et = env.time_s.to_numpy(float)
    temp = env.temperature_c.to_numpy(float) + 273.15
    moist = env.moisture.to_numpy(float)
    rt = rad.time_s.to_numpy(float)
    rr = rad.radius_cm.to_numpy(float) / 100.0

    def environment(t):
        return (
            float(np.interp(t, et, temp, left=temp[0], right=temp[-1])),
            float(np.interp(t, et, moist, left=moist[0], right=moist[-1])),
        )

    def radius(t):
        return float(np.interp(t, rt, rr, left=rr[0], right=rr[-1]))

    return env, rad, environment, radius


def geometry_from_moisture(c, radius_m, a_faces):
    """Return physical faces, centers, dry-density ratio, beta and local stretch."""
    da = np.diff(a_faces)
    loss = np.maximum(C0 - np.asarray(c), 0.0)
    loss_integral = float(np.dot(loss, da))
    shrink = max(R0 - radius_m, 0.0)

    if shrink <= 1.0e-15:
        stretch = np.ones_like(loss)
        beta = 0.0
    elif loss_integral <= 1.0e-14:
        # Picard 的首次几何猜测；解出非均匀含水率后即由下一次迭代替换。
        stretch = np.full_like(loss, radius_m / R0)
        beta = np.nan
    else:
        beta = shrink / loss_integral
        stretch = 1.0 - beta * loss

    if np.min(stretch) <= 0.0:
        raise FloatingPointError(
            f"局部径向伸长率非正：min={np.min(stretch):.6g}, "
            f"beta={beta:.6g}, R={radius_m:.9g}"
        )

    r_faces = np.concatenate([[0.0], np.cumsum(stretch * da)])
    # 消除浮点累计误差；非回退分支理论上严格等于附件半径。
    if abs(r_faces[-1] - radius_m) > 2.0e-11:
        raise FloatingPointError(
            f"内部映射未闭合外半径：mapped={r_faces[-1]}, observed={radius_m}"
        )
    r_faces[-1] = radius_m
    r_centers = 0.5 * (r_faces[:-1] + r_faces[1:])
    ref_area = a_faces[1:] ** 2 - a_faces[:-1] ** 2
    cur_area = r_faces[1:] ** 2 - r_faces[:-1] ** 2
    dry_density_ratio = ref_area / cur_area
    return r_faces, r_centers, dry_density_ratio, beta, stretch


def surface_state(c_center, t_center, delta, c_env, t_env, qratio_surface):
    cs, ts = float(c_center), float(t_center)
    for _ in range(30):
        k_s = float(conductivity(cs))
        heat_eff = 1.0 / (delta / k_s + 1.0 / H)
        ts_new = t_center + delta / k_s * heat_eff * (t_env - t_center)
        d_s = float(diffusivity(cs, ts_new))
        mass_eff = 1.0 / (delta / d_s + 1.0 / HM)
        cs_new = c_center + delta / d_s * mass_eff * (c_env - c_center)
        if abs(cs_new - cs) < 1e-12 and abs(ts_new - ts) < 1e-9:
            cs, ts = cs_new, ts_new
            break
        cs, ts = cs_new, ts_new
    # qratio multiplies the physical water flux but does not change the series resistance.
    return cs, ts, mass_eff * qratio_surface, heat_eff


def implicit_step(c_cur, t_cur, c_prev, t_prev, t_new_s, dt, env_fn, radius_fn,
                  a_faces, first, tol=2e-9, max_iter=50):
    n = len(c_cur)
    ref_mass_bar = np.pi * L_CYL * (a_faces[1:] ** 2 - a_faces[:-1] ** 2)
    radius_m = radius_fn(t_new_s)
    t_env, c_env = env_fn(t_new_s)
    c_guess = c_cur.copy()
    t_guess = t_cur.copy()
    fac = 1.0 if first else 1.5

    for iteration in range(1, max_iter + 1):
        r_faces, r_centers, qratio, beta, stretch = geometry_from_moisture(
            c_guess, radius_m, a_faces
        )
        distances = np.diff(r_centers)
        current_volume = np.pi * L_CYL * (r_faces[1:] ** 2 - r_faces[:-1] ** 2)

        dcoef = diffusivity(c_guess, t_guess)
        qd = qratio * dcoef
        qd_face = harmonic(qd[:-1], qd[1:])
        g_left = np.zeros(n)
        g_right = np.zeros(n)
        if n > 1:
            area_internal = 2.0 * np.pi * L_CYL * r_faces[1:-1]
            conductance = area_internal * qd_face / distances
            g_left[1:] = conductance
            g_right[:-1] = conductance
        delta_surface = radius_m - r_centers[-1]
        cs, ts, mass_eff_q, _ = surface_state(
            c_guess[-1], t_guess[-1], delta_surface, c_env, t_env, qratio[-1]
        )
        g_right[-1] = 2.0 * np.pi * L_CYL * radius_m * mass_eff_q
        diag = fac * ref_mass_bar + dt * (g_left + g_right)
        rhs = ref_mass_bar * (c_cur if first else 2.0 * c_cur - 0.5 * c_prev)
        rhs[-1] += dt * g_right[-1] * c_env
        c_new = tridiagonal(-dt * g_left[1:], diag, -dt * g_right[:-1], rhs)
        c_new = np.maximum(c_new, 1e-12)

        # Heat equation: preserve the attached Julia code's effective volumetric heat capacity.
        r_faces_h, r_centers_h, qratio_h, beta_h, stretch_h = geometry_from_moisture(
            c_new, radius_m, a_faces
        )
        distances_h = np.diff(r_centers_h)
        current_volume_h = np.pi * L_CYL * (r_faces_h[1:] ** 2 - r_faces_h[:-1] ** 2)
        kcoef = conductivity(c_new)
        k_face = harmonic(kcoef[:-1], kcoef[1:])
        g_left_h = np.zeros(n)
        g_right_h = np.zeros(n)
        if n > 1:
            area_internal_h = 2.0 * np.pi * L_CYL * r_faces_h[1:-1]
            conductance_h = area_internal_h * k_face / distances_h
            g_left_h[1:] = conductance_h
            g_right_h[:-1] = conductance_h
        delta_surface_h = radius_m - r_centers_h[-1]
        cs_h, ts_h, _, heat_eff = surface_state(
            c_new[-1], t_guess[-1], delta_surface_h, c_env, t_env, qratio_h[-1]
        )
        g_right_h[-1] = 2.0 * np.pi * L_CYL * radius_m * heat_eff
        cv = rho_eq(c_new) * cp(c_new)
        diag_h = fac * current_volume_h * cv + dt * (g_left_h + g_right_h)
        rhs_h = current_volume_h * cv * (
            t_cur if first else 2.0 * t_cur - 0.5 * t_prev
        )
        rhs_h[-1] += dt * g_right_h[-1] * t_env
        t_new = tridiagonal(-dt * g_left_h[1:], diag_h, -dt * g_right_h[:-1], rhs_h)

        err = max(
            float(np.max(np.abs(c_new - c_guess) / (1e-8 + np.abs(c_new)))),
            float(np.max(np.abs(t_new - t_guess) / (1e-6 + np.abs(t_new)))),
        )
        c_guess = 0.7 * c_new + 0.3 * c_guess
        t_guess = 0.7 * t_new + 0.3 * t_guess
        if err < tol:
            c_guess, t_guess = c_new, t_new
            break
    else:
        raise RuntimeError(f"Picard不收敛：t={t_new_s}, residual={err}")

    r_faces, r_centers, qratio, beta, stretch = geometry_from_moisture(
        c_guess, radius_m, a_faces
    )
    delta_surface = radius_m - r_centers[-1]
    cs, ts, _, _ = surface_state(
        c_guess[-1], t_guess[-1], delta_surface, c_env, t_env, qratio[-1]
    )
    return c_guess, t_guess, r_faces, r_centers, qratio, beta, stretch, cs, ts, iteration, err


def interpolate_profile(values, surface, centers, radius_m, query):
    coords = np.concatenate([[0.0], centers, [radius_m]])
    vals = np.concatenate([[values[0]], values, [surface]])
    out = np.full(len(query), np.nan)
    valid = query <= radius_m + 1e-12
    out[valid] = np.interp(query[valid], coords, vals)
    return out


def frame_indices(n_times, max_frames):
    if n_times <= 1:
        return np.array([0], dtype=int)
    count = min(n_times, max_frames)
    return np.unique(np.linspace(0, n_times - 1, count).round().astype(int))


def radial_to_disk(profile, query_m, radius_m, x_m, y_m):
    xx, yy = np.meshgrid(x_m, y_m, indexing="xy")
    rr = np.sqrt(xx ** 2 + yy ** 2)
    field = np.full(rr.shape, np.nan)
    inside = rr <= radius_m + 1e-12
    field[inside] = np.interp(rr[inside], query_m, profile)
    return field


def finite_limits(values):
    finite = np.asarray(values)[np.isfinite(values)]
    lower, upper = float(np.min(finite)), float(np.max(finite))
    if np.isclose(lower, upper):
        upper = lower + 1e-12
    return lower, upper


def write_visualizations(problem: Path, result, outdir: Path, grid_n=VIZ_GRID_N,
                         max_frames=VIZ_MAX_FRAMES, fps=VIZ_FPS):
    """Write moving-boundary time-radius heatmaps and a three-field disk GIF."""
    heatmap_dir = outdir / "heatmaps"
    animation_dir = outdir / "animations"
    heatmap_dir.mkdir(parents=True, exist_ok=True)
    animation_dir.mkdir(parents=True, exist_ok=True)

    history = result["history"]
    query_m = result["query_m"]
    time_h = history["time_s"].to_numpy(float) / 3600.0
    radius_cm = history["radius_m"].to_numpy(float) * 100.0
    fields = {
        "moisture": (result["moisture_profiles"], "Moisture / (kg/kg)", "viridis"),
        "temperature": (result["temperature_profiles"], "Temperature / degC", "plasma"),
        "dry_density": (result["density_profiles"], "Dry density / (kg/m^3)", "magma"),
    }

    for name, (values, label, cmap) in fields.items():
        vmin, vmax = finite_limits(values)
        fig, ax = plt.subplots(figsize=(8.5, 5.2))
        image = ax.imshow(
            values, origin="lower", aspect="auto",
            extent=[0.0, R0 * 100.0, time_h[0], time_h[-1]],
            vmin=vmin, vmax=vmax, cmap=cmap,
        )
        ax.plot(radius_cm, time_h, color="black", linewidth=1.5, label="Moving boundary")
        ax.set_xlabel("Radius / cm")
        ax.set_ylabel("Time / h")
        ax.set_title(f"{name.replace('_', ' ').title()} evolution")
        ax.legend(loc="lower left")
        fig.colorbar(image, ax=ax, label=label)
        fig.tight_layout()
        fig.savefig(heatmap_dir / f"{name}_time_radius_heatmap.png", dpi=180)
        plt.close(fig)

    x_cm = np.linspace(-R0 * 100.0, R0 * 100.0, int(grid_n))
    x_m = x_cm / 100.0
    frame_idx = frame_indices(len(time_h), max_frames)
    bounds = [finite_limits(result[key]) for key in
              ("moisture_profiles", "temperature_profiles", "density_profiles")]
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 5.0), constrained_layout=True)
    images = []
    colorbars = []
    titles = ["Moisture", "Temperature", "Dry density"]
    labels = ["kg/kg", "degC", "kg/m^3"]
    cmaps = ["viridis", "plasma", "magma_r"]
    first = frame_idx[0]
    for ax, key, title, label, cmap, (vmin, vmax) in zip(
            axes, ("moisture_profiles", "temperature_profiles", "density_profiles"),
            titles, labels, cmaps, bounds):
        field = radial_to_disk(result[key][first], query_m, history.radius_m.iloc[first], x_m, x_m)
        image = ax.imshow(
            field, origin="lower", extent=[x_cm[0], x_cm[-1], x_cm[0], x_cm[-1]],
            vmin=vmin, vmax=vmax, cmap=cmap,
        )
        images.append(image)
        colorbars.append(fig.colorbar(image, ax=ax, shrink=0.82, label=label))
        ax.set_aspect("equal")
        ax.set_xlabel("x / cm")
        ax.set_ylabel("y / cm")
        ax.set_title(title)

    circles = []
    for ax in axes:
        circle = plt.Circle((0.0, 0.0), radius_cm[first], fill=False,
                            color="black", linewidth=1.4)
        ax.add_patch(circle)
        circles.append(circle)
    title = fig.suptitle("")

    def update(frame_number):
        index = int(frame_idx[frame_number])
        current_radius = history.radius_m.iloc[index]
        for image, key in zip(images, ("moisture_profiles", "temperature_profiles",
                                       "density_profiles")):
            image.set_data(radial_to_disk(result[key][index], query_m,
                                          current_radius, x_m, x_m))
        for circle in circles:
            circle.set_radius(current_radius * 100.0)
        title.set_text(f"Axisymmetric moving-boundary fields, t={time_h[index]:.2f} h")
        return (*images, *circles, title)

    animation = FuncAnimation(fig, update, frames=len(frame_idx), interval=1000.0 / fps,
                              blit=False, repeat=True)
    animation.save(animation_dir / "moisture_temperature_dry_density_2d.gif",
                   writer=PillowWriter(fps=fps), dpi=100)
    plt.close(fig)


def simulate(problem: Path, n: int, dt: float, max_hours: float, keep_history=True):
    _, _, env_fn, radius_fn = load_inputs(problem)
    a_faces = np.linspace(0.0, R0, n + 1)
    c_prev = np.full(n, C0)
    t_prev = np.full(n, T0_K)
    c_cur = c_prev.copy()
    t_cur = t_prev.copy()
    save_every = max(1, round(SAVE_DT / dt))
    if abs(save_every * dt - SAVE_DT) > 1e-9:
        raise ValueError("SAVE_DT必须是dt的整数倍")
    query = np.arange(0.0, R0 + 1e-12, 0.001)
    records = []
    profiles = []
    temperature_profiles = []
    density_profiles = []
    query_m = query.copy()
    rho_d0 = float(rho_d_appendix(C0))
    t = 0.0
    max_old = C0
    dry_time = np.nan
    max_picard = 0
    max_residual = 0.0
    min_stretch_all = 1.0
    q0_appendix = float(rho_d_appendix(C0))

    def record_state(time_s, c, temp, rf, rc, qr, beta, stretch, cs, ts, it, residual):
        if not keep_history:
            return
        dry_mass_ratio = float(np.sum(qr * np.diff(rf ** 2)) / R0 ** 2)
        appendix_mass_ratio = float(
            np.sum(rho_d_appendix(c) * np.diff(rf ** 2)) / (q0_appendix * R0 ** 2)
        )
        records.append({
            "time_s": time_s,
            "radius_m": rf[-1],
            "center_c": c[0],
            "surface_c": cs,
            "center_t_c": temp[0] - 273.15,
            "surface_t_c": ts - 273.15,
            "max_c": np.max(c),
            "beta_per_kgkg": beta,
            "min_local_stretch": np.min(stretch),
            "dry_mass_ratio": dry_mass_ratio,
            "appendix_density_mass_ratio": appendix_mass_ratio,
            "picard_iterations": it,
            "picard_residual": residual,
        })
        profiles.append(interpolate_profile(c, cs, rc, rf[-1], query))
        temperature_profiles.append(
            interpolate_profile(temp - 273.15, ts - 273.15, rc, rf[-1], query)
        )
        density_profiles.append(
            interpolate_profile(rho_d0 * qr, rho_d0 * qr[-1], rc, rf[-1], query)
        )

    rf0, rc0, qr0, beta0, stretch0 = geometry_from_moisture(c_cur, R0, a_faces)
    record_state(0.0, c_cur, t_cur, rf0, rc0, qr0, beta0, stretch0, C0, T0_K, 0, 0.0)
    step = 0
    final = None

    while t < max_hours * 3600.0 - 1e-12:
        step += 1
        t_new = step * dt
        result = implicit_step(
            c_cur, t_cur, c_prev, t_prev, t_new, dt, env_fn, radius_fn, a_faces, step == 1
        )
        c_new, temp_new, rf, rc, qr, beta, stretch, cs, ts, it, residual = result
        max_new = float(np.max(c_new))
        max_picard = max(max_picard, it)
        max_residual = max(max_residual, residual)
        min_stretch_all = min(min_stretch_all, float(np.min(stretch)))

        if step % save_every == 0:
            record_state(t_new, c_new, temp_new, rf, rc, qr, beta, stretch, cs, ts, it, residual)

        if max_new <= C_TARGET:
            fraction = (max_old - C_TARGET) / (max_old - max_new)
            dry_time = t_new - dt + fraction * dt
            # The sub-step state is linearly interpolated, then geometry is rebuilt at exact time.
            c_end = (1.0 - fraction) * c_cur + fraction * c_new
            t_end = (1.0 - fraction) * t_cur + fraction * temp_new
            r_end = radius_fn(dry_time)
            rf_end, rc_end, qr_end, beta_end, stretch_end = geometry_from_moisture(
                c_end, r_end, a_faces
            )
            te, ce = env_fn(dry_time)
            cs_end, ts_end, _, _ = surface_state(
                c_end[-1], t_end[-1], r_end - rc_end[-1], ce, te, qr_end[-1]
            )
            final = (c_end, t_end, rf_end, rc_end, qr_end, beta_end, stretch_end, cs_end, ts_end)
            if keep_history and (not records or abs(records[-1]["time_s"] - dry_time) > 1e-8):
                record_state(dry_time, c_end, t_end, rf_end, rc_end, qr_end, beta_end,
                             stretch_end, cs_end, ts_end, it, residual)
            break

        c_prev, c_cur = c_cur, c_new
        t_prev, t_cur = t_cur, temp_new
        max_old = max_new
        t = t_new

    if final is None:
        raise RuntimeError(f"{max_hours} h内未达到干燥阈值")

    history = pd.DataFrame(records)
    profile_df = pd.DataFrame(np.vstack(profiles), columns=[f"{100*x:.1f}" for x in query])
    profile_df.insert(0, "时间/s", history.time_s)
    return {
        "n": n,
        "dt": dt,
        "dry_time_s": dry_time,
        "history": history,
        "profiles": profile_df,
        "query_m": query_m,
        "moisture_profiles": np.vstack(profiles),
        "temperature_profiles": np.vstack(temperature_profiles),
        "density_profiles": np.vstack(density_profiles),
        "final": final,
        "max_picard": max_picard,
        "max_residual": max_residual,
        "min_stretch": min_stretch_all,
    }


def write_outputs(problem: Path, result, outdir: Path):
    outdir.mkdir(parents=True, exist_ok=True)
    result["history"].to_csv(outdir / "history.csv", index=False, encoding="utf-8-sig")
    result["profiles"].to_csv(outdir / "result4_data.csv", index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(outdir / "result4.xlsx", engine="openpyxl") as writer:
        result["profiles"].to_excel(writer, index=False, sheet_name="水分浓度")
        result["history"].to_excel(writer, index=False, sheet_name="诊断")
    final = result["final"]
    c, temp, rf, rc, qr, beta, stretch, cs, ts = final
    summary = {
        "model": "local radial strain proportional to local moisture loss",
        "equation": "dr/da = 1 - beta(t)*(C0-C(a,t))",
        "n_cells": result["n"],
        "dt_s": result["dt"],
        "dry_time_s": result["dry_time_s"],
        "dry_time_h": result["dry_time_s"] / 3600.0,
        "final_radius_cm": rf[-1] * 100.0,
        "final_center_c": float(c[0]),
        "final_surface_c": float(cs),
        "final_center_temperature_c": float(temp[0] - 273.15),
        "final_surface_temperature_c": float(ts - 273.15),
        "final_beta_per_kgkg": float(beta),
        "minimum_local_radial_stretch": result["min_stretch"],
        "max_dry_mass_conservation_error": float(
            np.max(np.abs(result["history"].dry_mass_ratio - 1.0))
        ),
        "max_appendix_density_mass_error": float(
            np.max(np.abs(result["history"].appendix_density_mass_ratio - 1.0))
        ),
        "max_picard_iterations": result["max_picard"],
        "max_picard_residual": result["max_residual"],
    }
    (outdir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=400)
    parser.add_argument("--dt", type=float, default=30.0)
    parser.add_argument("--max-hours", type=float, default=72.0)
    parser.add_argument("--outdir", type=Path, default=None)
    parser.add_argument("--viz-grid", type=int, default=VIZ_GRID_N)
    parser.add_argument("--viz-max-frames", type=int, default=VIZ_MAX_FRAMES)
    parser.add_argument("--viz-fps", type=int, default=VIZ_FPS)
    parser.add_argument("--no-visualization", action="store_true")
    args = parser.parse_args()
    pkg_root = Path(__file__).resolve().parent.parent  # 支撑材料代码包根 release/code
    problem = pkg_root / "data"                        # 附件1.xlsx、附件2.xlsx 所在目录（可移植，不依赖本机路径）
    outdir = args.outdir or pkg_root / "results" / "q4_moisture_strain"
    result = simulate(problem, args.n, args.dt, args.max_hours, keep_history=True)
    summary = write_outputs(problem, result, outdir)
    if not args.no_visualization:
        write_visualizations(
            problem, result, outdir,
            grid_n=args.viz_grid,
            max_frames=args.viz_max_frames,
            fps=args.viz_fps,
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
