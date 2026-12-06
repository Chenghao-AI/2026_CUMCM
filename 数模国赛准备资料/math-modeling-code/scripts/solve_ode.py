#!/usr/bin/env python3
"""通过用户模型模块和 scipy.solve_ivp 求解常微分方程。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp

from common import (
    configure_plotting,
    ensure_writable,
    load_user_module,
    output_directory,
    run_cli,
    save_figure,
    write_json,
)


EXAMPLE_CONFIG = {
    "model_module": "ode_model.py",
    "params": {"growth_rate": 0.8, "capacity": 10.0},
    "t_span": [0.0, 12.0],
    "y0": [0.5],
    "state_names": ["population"],
    "units": {"time": "s", "population": "a.u."},
    "t_eval": {"num": 600},
    "method": "RK45",
    "rtol": 1e-8,
    "atol": 1e-10,
    "plot": {"title": "ODE 时序", "output": "ode_solution.png"},
    "output_dir": "outputs/solve_ode",
    "overwrite": False,
}


def evaluation_grid(spec: Any, t_span: tuple[float, float]) -> np.ndarray | None:
    if spec is None:
        return None
    if isinstance(spec, list):
        values = np.asarray(spec, dtype=float)
    elif isinstance(spec, dict):
        values = np.linspace(t_span[0], t_span[1], int(spec.get("num", 500)))
    else:
        raise TypeError("t_eval 必须是数值列表、{num: ...} 或 null。")
    if values.ndim != 1 or len(values) < 2 or values[0] < t_span[0] or values[-1] > t_span[1]:
        raise ValueError("t_eval 必须是一维、至少两个点且位于 t_span 内。")
    if np.any(np.diff(values) <= 0):
        raise ValueError("t_eval 必须严格递增。")
    return values


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    for key in ("model_module", "t_span", "y0"):
        if key not in config:
            raise KeyError(f"缺少 {key}。")
    module = load_user_module(config_path, str(config["model_module"]), name="ode")
    if not hasattr(module, "rhs"):
        raise AttributeError("ODE 用户模块必须定义 rhs(t, y, params)。")
    params = config.get("params", {})
    y0 = np.asarray(config["y0"], dtype=float)
    t_values = tuple(map(float, config["t_span"]))
    if len(t_values) != 2 or not t_values[0] < t_values[1] or y0.ndim != 1:
        raise ValueError("t_span 必须为 [start, end]，y0 必须为一维数组。")
    t_eval = evaluation_grid(config.get("t_eval", {"num": 500}), t_values)
    events = module.build_events(params) if hasattr(module, "build_events") else None
    if events is not None and not callable(events) and not isinstance(events, (list, tuple)):
        raise TypeError("build_events(params) 必须返回事件函数或事件函数列表。")

    def rhs(t: float, y: np.ndarray) -> np.ndarray:
        value = np.asarray(module.rhs(t, y, params), dtype=float)
        if value.shape != y.shape:
            raise ValueError(f"rhs 返回形状 {value.shape}，期望 {y.shape}。")
        return value

    solution = solve_ivp(
        rhs,
        t_values,
        y0,
        method=str(config.get("method", "RK45")),
        t_eval=t_eval,
        rtol=float(config.get("rtol", 1e-8)),
        atol=float(config.get("atol", 1e-10)),
        max_step=float(config.get("max_step", np.inf)),
        events=events,
    )
    if not solution.success:
        raise RuntimeError(f"ODE 求解失败：{solution.message}")
    if not np.all(np.isfinite(solution.y)):
        raise FloatingPointError("ODE 解包含 NaN 或 inf。")

    state_names = [str(name) for name in config.get("state_names", [f"y{i}" for i in range(y0.size)])]
    if len(state_names) != y0.size or len(set(state_names)) != len(state_names):
        raise ValueError("state_names 数量必须与 y0 一致且不能重复。")
    units = config.get("units", {})
    time_name = f"time / {units['time']}" if units.get("time") else "time"
    columns = {
        time_name: solution.t,
        **{
            (f"{name} / {units[name]}" if units.get(name) else name): solution.y[index]
            for index, name in enumerate(state_names)
        },
    }
    frame = pd.DataFrame(columns)

    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    data_path = output_dir / str(config.get("output", "ode_solution.csv"))
    summary_path = output_dir / str(config.get("summary", "ode_summary.json"))
    ensure_writable(data_path, overwrite=overwrite)
    frame.to_csv(data_path, index=False, encoding="utf-8-sig")

    plot = config.get("plot", {})
    plt = configure_plotting()
    phase = plot.get("phase_indices")
    if phase is not None:
        if not isinstance(phase, list) or len(phase) != 2:
            raise ValueError("plot.phase_indices 必须为两个状态索引。")
        phase_indices = [int(value) for value in phase]
        if min(phase_indices) < 0 or max(phase_indices) >= y0.size:
            raise IndexError("plot.phase_indices 超出状态范围。")
        fig, axes = plt.subplots(1, 2, figsize=tuple(plot.get("figsize", [10.5, 4.2])))
        ax_time, ax_phase = axes
    else:
        fig, ax_time = plt.subplots(figsize=tuple(plot.get("figsize", [7.2, 4.5])))
        ax_phase = None
    for index, name in enumerate(state_names):
        ax_time.plot(solution.t, solution.y[index], linewidth=1.8, label=name)
    ax_time.set_xlabel(time_name)
    ax_time.set_ylabel(str(plot.get("ylabel", "state")))
    ax_time.set_title(str(plot.get("title", "ODE 数值解")))
    ax_time.legend()
    if ax_phase is not None:
        i, j = phase_indices
        ax_phase.plot(solution.y[i], solution.y[j], linewidth=1.6)
        ax_phase.set_xlabel(state_names[i])
        ax_phase.set_ylabel(state_names[j])
        ax_phase.set_title(str(plot.get("phase_title", "相轨迹")))
    figure_path = output_dir / str(plot.get("output", "ode_solution.png"))
    save_figure(fig, figure_path, overwrite=overwrite, dpi=int(plot.get("dpi", 300)))
    plt.close(fig)

    event_times = [event.tolist() for event in (solution.t_events or [])]
    summary = {
        "success": bool(solution.success),
        "message": str(solution.message),
        "method": str(config.get("method", "RK45")),
        "nfev": int(solution.nfev),
        "njev": None if solution.njev is None else int(solution.njev),
        "nlu": None if solution.nlu is None else int(solution.nlu),
        "points": int(solution.t.size),
        "event_times": event_times,
        "data": str(data_path),
        "figure": str(figure_path),
    }
    write_json(summary_path, summary, overwrite=overwrite)
    summary["summary"] = str(summary_path)
    return summary


if __name__ == "__main__":
    run_cli(
        description="加载用户 rhs 模型并用 scipy.solve_ivp 求解 ODE。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
