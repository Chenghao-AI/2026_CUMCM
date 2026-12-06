#!/usr/bin/env python3
"""有限差分求解常见 PDE，并提供用户离散 RHS 的一维方法线接口。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp

from common import (
    configure_plotting,
    ensure_writable,
    expression_function,
    load_user_module,
    output_directory,
    run_cli,
    save_figure,
    write_json,
)


EXAMPLE_CONFIG = {
    "equation": "heat1d",
    "params": {"alpha": 0.1},
    "grid": {"length": 1.0, "nx": 101},
    "t_span": [0.0, 0.2],
    "dt": 0.0004,
    "initial_expression": "sin(pi*x)",
    "boundary": {"left": 0.0, "right": 0.0},
    "snapshots": {"num": 9},
    "units": {"x": "m", "time": "s", "u": "K"},
    "plot": {"kind": "heatmap", "title": "热方程时空演化", "output": "pde_solution.png"},
    "output_dir": "outputs/solve_pde",
    "overwrite": False,
}


def validate_span(config: Mapping[str, Any]) -> tuple[float, float]:
    span = tuple(map(float, config.get("t_span", [])))
    if len(span) != 2 or not span[0] < span[1]:
        raise ValueError("t_span 必须是严格递增的 [start, end]。")
    return span


def time_grid(t_span: tuple[float, float], requested_dt: float) -> tuple[np.ndarray, float]:
    if requested_dt <= 0:
        raise ValueError("dt 必须为正数。")
    steps = int(np.ceil((t_span[1] - t_span[0]) / requested_dt))
    times = np.linspace(t_span[0], t_span[1], steps + 1)
    return times, float(times[1] - times[0])


def snapshot_steps(times: np.ndarray, spec: Any) -> np.ndarray:
    if isinstance(spec, dict):
        requested = np.linspace(times[0], times[-1], int(spec.get("num", 9)))
    elif isinstance(spec, list):
        requested = np.asarray(spec, dtype=float)
    else:
        raise TypeError("snapshots 必须是 {num: ...} 或时间列表。")
    if requested.size < 2 or np.any(requested < times[0]) or np.any(requested > times[-1]):
        raise ValueError("snapshots 至少含两个位于 t_span 内的时刻。")
    indices = np.unique(np.abs(times[:, None] - requested[None, :]).argmin(axis=0))
    return np.unique(np.concatenate(([0], indices, [len(times) - 1]))).astype(int)


def evaluate_initial(expression: str, names: list[str], arrays: list[np.ndarray], shape: tuple[int, ...]) -> np.ndarray:
    _, function = expression_function(expression, names)
    with np.errstate(all="ignore"):
        values = np.asarray(function(*arrays))
    if values.ndim == 0:
        values = np.full(shape, values)
    values = np.broadcast_to(values, shape)
    if np.iscomplexobj(values) and np.any(np.abs(values.imag) > 1e-12):
        raise ValueError("初值表达式在网格上产生复数。")
    values = np.asarray(values.real, dtype=float)
    if not np.all(np.isfinite(values)):
        raise ValueError("初值表达式在网格上产生 NaN 或 inf。")
    return values.copy()


def boundaries_1d(config: Mapping[str, Any]) -> tuple[float, float]:
    boundary = config.get("boundary", {})
    return float(boundary.get("left", 0.0)), float(boundary.get("right", 0.0))


def apply_boundary_2d(u: np.ndarray, boundary: Mapping[str, Any]) -> None:
    u[:, 0] = float(boundary.get("left", 0.0))
    u[:, -1] = float(boundary.get("right", 0.0))
    u[0, :] = float(boundary.get("bottom", 0.0))
    u[-1, :] = float(boundary.get("top", 0.0))


def solve_heat1d(config: Mapping[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    grid = config.get("grid", {})
    length, nx = float(grid.get("length", 1.0)), int(grid.get("nx", 101))
    if length <= 0 or nx < 3:
        raise ValueError("heat1d 要求 grid.length > 0 且 nx >= 3。")
    x = np.linspace(0.0, length, nx)
    dx = float(x[1] - x[0])
    t_span = validate_span(config)
    times, dt = time_grid(t_span, float(config["dt"]))
    alpha = float(config.get("params", {}).get("alpha", 1.0))
    ratio = alpha * dt / dx**2
    if alpha <= 0 or ratio > 0.5 + 1e-12:
        raise ValueError(f"heat1d 显式格式不稳定：alpha*dt/dx^2={ratio:.6g}，要求 <= 0.5。")
    u = evaluate_initial(str(config.get("initial_expression", "0")), ["x"], [x], x.shape)
    left, right = boundaries_1d(config)
    u[0], u[-1] = left, right
    indices = snapshot_steps(times, config.get("snapshots", {"num": 9}))
    wanted = set(indices.tolist())
    saved, saved_times = [u.copy()], [times[0]]
    for step in range(1, len(times)):
        next_u = u.copy()
        next_u[1:-1] = u[1:-1] + ratio * (u[2:] - 2.0 * u[1:-1] + u[:-2])
        next_u[0], next_u[-1] = left, right
        u = next_u
        if step in wanted:
            saved.append(u.copy())
            saved_times.append(times[step])
    return x, np.asarray(saved_times), np.asarray(saved), {"alpha_dt_dx2": ratio, "limit": 0.5}


def solve_wave1d(config: Mapping[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    grid = config.get("grid", {})
    length, nx = float(grid.get("length", 1.0)), int(grid.get("nx", 201))
    if length <= 0 or nx < 3:
        raise ValueError("wave1d 要求 grid.length > 0 且 nx >= 3。")
    x = np.linspace(0.0, length, nx)
    dx = float(x[1] - x[0])
    t_span = validate_span(config)
    times, dt = time_grid(t_span, float(config["dt"]))
    speed = float(config.get("params", {}).get("c", 1.0))
    courant = speed * dt / dx
    if speed <= 0 or courant > 1.0 + 1e-12:
        raise ValueError(f"wave1d 显式格式不稳定：c*dt/dx={courant:.6g}，要求 <= 1。")
    previous = evaluate_initial(str(config.get("initial_expression", "0")), ["x"], [x], x.shape)
    velocity = evaluate_initial(str(config.get("initial_velocity_expression", "0")), ["x"], [x], x.shape)
    left, right = boundaries_1d(config)
    previous[0], previous[-1] = left, right
    current = previous.copy()
    current[1:-1] = (
        previous[1:-1]
        + dt * velocity[1:-1]
        + 0.5 * courant**2 * (previous[2:] - 2.0 * previous[1:-1] + previous[:-2])
    )
    current[0], current[-1] = left, right
    indices = snapshot_steps(times, config.get("snapshots", {"num": 9}))
    wanted = set(indices.tolist())
    saved, saved_times = [previous.copy()], [times[0]]
    if 1 in wanted and len(times) > 1:
        saved.append(current.copy())
        saved_times.append(times[1])
    for step in range(2, len(times)):
        next_u = current.copy()
        next_u[1:-1] = (
            2.0 * current[1:-1]
            - previous[1:-1]
            + courant**2 * (current[2:] - 2.0 * current[1:-1] + current[:-2])
        )
        next_u[0], next_u[-1] = left, right
        previous, current = current, next_u
        if step in wanted:
            saved.append(current.copy())
            saved_times.append(times[step])
    return x, np.asarray(saved_times), np.asarray(saved), {"courant": courant, "limit": 1.0}


def solve_heat2d(config: Mapping[str, Any]) -> tuple[tuple[np.ndarray, np.ndarray], np.ndarray, np.ndarray, dict[str, Any]]:
    grid = config.get("grid", {})
    lx, ly = float(grid.get("x_length", 1.0)), float(grid.get("y_length", 1.0))
    nx, ny = int(grid.get("nx", 81)), int(grid.get("ny", 81))
    if min(lx, ly) <= 0 or min(nx, ny) < 3:
        raise ValueError("heat2d 要求正长度且 nx、ny >= 3。")
    x, y = np.linspace(0.0, lx, nx), np.linspace(0.0, ly, ny)
    dx, dy = float(x[1] - x[0]), float(y[1] - y[0])
    xx, yy = np.meshgrid(x, y, indexing="xy")
    t_span = validate_span(config)
    times, dt = time_grid(t_span, float(config["dt"]))
    alpha = float(config.get("params", {}).get("alpha", 1.0))
    rx, ry = alpha * dt / dx**2, alpha * dt / dy**2
    if alpha <= 0 or rx + ry > 0.5 + 1e-12:
        raise ValueError(f"heat2d 显式格式不稳定：rx+ry={rx + ry:.6g}，要求 <= 0.5。")
    u = evaluate_initial(
        str(config.get("initial_expression", "0")), ["x", "y"], [xx, yy], xx.shape
    )
    boundary = config.get("boundary", {})
    apply_boundary_2d(u, boundary)
    indices = snapshot_steps(times, config.get("snapshots", {"num": 5}))
    wanted = set(indices.tolist())
    saved, saved_times = [u.copy()], [times[0]]
    for step in range(1, len(times)):
        next_u = u.copy()
        next_u[1:-1, 1:-1] = (
            u[1:-1, 1:-1]
            + rx * (u[1:-1, 2:] - 2.0 * u[1:-1, 1:-1] + u[1:-1, :-2])
            + ry * (u[2:, 1:-1] - 2.0 * u[1:-1, 1:-1] + u[:-2, 1:-1])
        )
        apply_boundary_2d(next_u, boundary)
        u = next_u
        if step in wanted:
            saved.append(u.copy())
            saved_times.append(times[step])
    return (x, y), np.asarray(saved_times), np.asarray(saved), {"rx": rx, "ry": ry, "rx_plus_ry": rx + ry, "limit": 0.5}


def solve_custom_mol1d(config: Mapping[str, Any], config_path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    if "model_module" not in config:
        raise KeyError("custom_mol1d 需要 model_module。")
    module = load_user_module(config_path, str(config["model_module"]), name="pde")
    if not hasattr(module, "initial_condition") or not hasattr(module, "rhs"):
        raise AttributeError("PDE 用户模块必须定义 initial_condition(x, params) 与 rhs(t, u, x, params)。")
    grid = config.get("grid", {})
    length, nx = float(grid.get("length", 1.0)), int(grid.get("nx", 101))
    x = np.linspace(0.0, length, nx)
    params = config.get("params", {})
    initial = np.asarray(module.initial_condition(x, params), dtype=float)
    if initial.shape != x.shape or not np.all(np.isfinite(initial)):
        raise ValueError("initial_condition 必须返回与 x 同形的有限数组。")
    t_span = validate_span(config)
    requested = config.get("snapshots", {"num": 9})
    t_eval = np.linspace(t_span[0], t_span[1], int(requested.get("num", 9))) if isinstance(requested, dict) else np.asarray(requested, dtype=float)

    def rhs(t: float, u: np.ndarray) -> np.ndarray:
        state = module.apply_boundary(t, u.copy(), x, params) if hasattr(module, "apply_boundary") else u
        derivative = np.asarray(module.rhs(t, state, x, params), dtype=float)
        if derivative.shape != u.shape:
            raise ValueError("用户 PDE rhs 返回形状与状态不一致。")
        return derivative

    solution = solve_ivp(
        rhs,
        t_span,
        initial,
        method=str(config.get("method", "BDF")),
        t_eval=t_eval,
        rtol=float(config.get("rtol", 1e-7)),
        atol=float(config.get("atol", 1e-9)),
    )
    if not solution.success or not np.all(np.isfinite(solution.y)):
        raise RuntimeError(f"custom_mol1d 求解失败：{solution.message}")
    values = solution.y.T
    if hasattr(module, "apply_boundary"):
        values = np.asarray(
            [module.apply_boundary(t, u.copy(), x, params) for t, u in zip(solution.t, values)]
        )
    stability = module.stability_report(config, x, params) if hasattr(module, "stability_report") else {"provided_by_model": False}
    return x, solution.t, values, dict(stability)


def long_frame_1d(x: np.ndarray, times: np.ndarray, values: np.ndarray, units: Mapping[str, str]) -> pd.DataFrame:
    x_name = f"x / {units['x']}" if units.get("x") else "x"
    time_name = f"time / {units['time']}" if units.get("time") else "time"
    u_name = f"u / {units['u']}" if units.get("u") else "u"
    return pd.DataFrame(
        {time_name: np.repeat(times, len(x)), x_name: np.tile(x, len(times)), u_name: values.reshape(-1)}
    )


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    equation = str(config.get("equation", "heat1d")).lower()
    if equation == "heat1d":
        x, times, values, stability = solve_heat1d(config)
        dimension = 1
    elif equation == "wave1d":
        x, times, values, stability = solve_wave1d(config)
        dimension = 1
    elif equation == "heat2d":
        (x, y), times, values, stability = solve_heat2d(config)
        dimension = 2
    elif equation == "custom_mol1d":
        x, times, values, stability = solve_custom_mol1d(config, config_path)
        dimension = 1
    else:
        raise ValueError("equation 仅支持 heat1d、wave1d、heat2d、custom_mol1d。")
    if not np.all(np.isfinite(values)):
        raise FloatingPointError("PDE 解包含 NaN 或 inf。")

    units = config.get("units", {})
    if dimension == 1:
        frame = long_frame_1d(x, times, values, units)
    else:
        xx, yy = np.meshgrid(x, y, indexing="xy")
        time_name = f"time / {units['time']}" if units.get("time") else "time"
        x_name = f"x / {units['x']}" if units.get("x") else "x"
        y_name = f"y / {units['y']}" if units.get("y") else "y"
        u_name = f"u / {units['u']}" if units.get("u") else "u"
        frame = pd.DataFrame(
            {
                time_name: np.repeat(times, xx.size),
                x_name: np.tile(xx.ravel(), len(times)),
                y_name: np.tile(yy.ravel(), len(times)),
                u_name: values.reshape(-1),
            }
        )

    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    data_path = output_dir / str(config.get("output", "pde_solution.csv"))
    summary_path = output_dir / str(config.get("summary", "pde_summary.json"))
    ensure_writable(data_path, overwrite=overwrite)
    frame.to_csv(data_path, index=False, encoding="utf-8-sig")

    plot = config.get("plot", {})
    kind = str(plot.get("kind", "heatmap")).lower()
    plt = configure_plotting()
    if dimension == 1:
        if kind == "surface":
            xx, tt = np.meshgrid(x, times, indexing="xy")
            fig = plt.figure(figsize=tuple(plot.get("figsize", [8.0, 5.8])))
            ax = fig.add_subplot(111, projection="3d")
            artist = ax.plot_surface(xx, tt, values, cmap=str(plot.get("cmap", "viridis")), linewidth=0)
            ax.set_zlabel(str(plot.get("zlabel", "u")))
        else:
            fig, ax = plt.subplots(figsize=tuple(plot.get("figsize", [7.4, 5.2])))
            artist = ax.imshow(
                values,
                origin="lower",
                aspect="auto",
                extent=[x[0], x[-1], times[0], times[-1]],
                cmap=str(plot.get("cmap", "viridis")),
            )
        ax.set_xlabel(str(plot.get("xlabel", f"x / {units['x']}" if units.get("x") else "x")))
        ax.set_ylabel(str(plot.get("ylabel", f"time / {units['time']}" if units.get("time") else "time")))
    else:
        xx, yy = np.meshgrid(x, y, indexing="xy")
        if kind == "surface":
            fig = plt.figure(figsize=tuple(plot.get("figsize", [8.0, 5.8])))
            ax = fig.add_subplot(111, projection="3d")
            artist = ax.plot_surface(xx, yy, values[-1], cmap=str(plot.get("cmap", "viridis")), linewidth=0)
            ax.set_zlabel(str(plot.get("zlabel", "u")))
        else:
            fig, ax = plt.subplots(figsize=tuple(plot.get("figsize", [7.0, 5.6])))
            artist = ax.contourf(xx, yy, values[-1], levels=int(plot.get("levels", 40)), cmap=str(plot.get("cmap", "viridis")))
        ax.set_xlabel(str(plot.get("xlabel", f"x / {units['x']}" if units.get("x") else "x")))
        ax.set_ylabel(str(plot.get("ylabel", f"y / {units['y']}" if units.get("y") else "y")))
    fig.colorbar(artist, ax=ax, label=str(plot.get("colorbar_label", f"u / {units['u']}" if units.get("u") else "u")))
    ax.set_title(str(plot.get("title", f"{equation} 数值解")))
    figure_path = output_dir / str(plot.get("output", "pde_solution.png"))
    save_figure(fig, figure_path, overwrite=overwrite, dpi=int(plot.get("dpi", 300)))
    plt.close(fig)

    summary = {
        "equation": equation,
        "dimension": dimension,
        "grid_shape": list(values.shape[1:]),
        "snapshots": int(len(times)),
        "time_start": float(times[0]),
        "time_end": float(times[-1]),
        "stability": stability,
        "minimum": float(np.min(values)),
        "maximum": float(np.max(values)),
        "data": str(data_path),
        "figure": str(figure_path),
    }
    write_json(summary_path, summary, overwrite=overwrite)
    summary["summary"] = str(summary_path)
    return summary


if __name__ == "__main__":
    run_cli(
        description="用显式 FDM 或用户方法线模块求解 PDE。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
