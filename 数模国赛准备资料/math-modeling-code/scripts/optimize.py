#!/usr/bin/env python3
"""通过用户目标函数模块执行连续、多起点或全局优化并记录收敛过程。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy.optimize import LinearConstraint, NonlinearConstraint, differential_evolution, dual_annealing, minimize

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
    "model_module": "optimization_model.py",
    "params": {},
    "variable_names": ["x1", "x2"],
    "units": {"x1": "a.u.", "x2": "a.u."},
    "x0": [0.0, 0.0],
    "bounds": [[-5.0, 5.0], [-5.0, 5.0]],
    "direction": "minimize",
    "method": "SLSQP",
    "multi_start": 8,
    "seed": 2026,
    "options": {"maxiter": 1000, "ftol": 1e-10},
    "plot": {"title": "优化收敛曲线", "output": "optimization_convergence.png"},
    "output_dir": "outputs/optimize",
    "overwrite": False,
}


def parse_bounds(config: Mapping[str, Any], size: int) -> list[tuple[float, float]]:
    raw = config.get("bounds")
    if not isinstance(raw, list) or len(raw) != size:
        raise ValueError("bounds 必须为每个变量提供 [lower, upper]。")
    bounds = [(float(pair[0]), float(pair[1])) for pair in raw]
    if any(not lower < upper for lower, upper in bounds):
        raise ValueError("每个 bounds 必须满足 lower < upper。")
    return bounds


def constraint_violation(constraints: Sequence[Any], x: np.ndarray) -> float | None:
    """尽可能从 SciPy 约束对象或字典约束计算最大违反量。"""
    violations: list[float] = []
    for constraint in constraints:
        if isinstance(constraint, dict):
            value = np.asarray(constraint["fun"](x), dtype=float)
            if str(constraint.get("type", "ineq")) == "eq":
                violations.append(float(np.max(np.abs(value))))
            else:
                violations.append(float(np.max(np.maximum(-value, 0.0))))
        elif isinstance(constraint, NonlinearConstraint):
            value = np.asarray(constraint.fun(x), dtype=float)
            lower, upper = np.asarray(constraint.lb), np.asarray(constraint.ub)
            violations.append(float(np.max(np.maximum.reduce([lower - value, value - upper, np.zeros_like(value)]))))
        elif isinstance(constraint, LinearConstraint):
            value = np.asarray(constraint.A @ x, dtype=float)
            lower, upper = np.asarray(constraint.lb), np.asarray(constraint.ub)
            violations.append(float(np.max(np.maximum.reduce([lower - value, value - upper, np.zeros_like(value)]))))
        else:
            return None
    return max(violations, default=0.0)


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    for key in ("model_module", "variable_names", "x0", "bounds"):
        if key not in config:
            raise KeyError(f"缺少 {key}。")
    module = load_user_module(config_path, str(config["model_module"]), name="optimization")
    if not hasattr(module, "objective"):
        raise AttributeError("优化用户模块必须定义 objective(x, params)。")
    params = config.get("params", {})
    names = [str(name) for name in config["variable_names"]]
    x0 = np.asarray(config["x0"], dtype=float)
    if x0.ndim != 1 or len(names) != x0.size or len(set(names)) != len(names):
        raise ValueError("variable_names 必须与一维 x0 等长且不重复。")
    bounds = parse_bounds(config, x0.size)
    lower = np.asarray([item[0] for item in bounds])
    upper = np.asarray([item[1] for item in bounds])
    if np.any(x0 < lower) or np.any(x0 > upper):
        raise ValueError("x0 必须位于 bounds 内。")
    constraints_raw = module.build_constraints(params) if hasattr(module, "build_constraints") else ()
    if constraints_raw is None:
        constraints: tuple[Any, ...] = ()
    elif isinstance(constraints_raw, (list, tuple)):
        constraints = tuple(constraints_raw)
    else:
        constraints = (constraints_raw,)

    direction = str(config.get("direction", "minimize")).lower()
    if direction not in {"minimize", "maximize"}:
        raise ValueError("direction 仅支持 minimize 或 maximize。")
    sign = 1.0 if direction == "minimize" else -1.0

    def real_objective(x: np.ndarray) -> float:
        value = float(module.objective(np.asarray(x, dtype=float), params))
        if not np.isfinite(value):
            raise FloatingPointError("目标函数返回 NaN 或 inf。")
        return value

    def internal_objective(x: np.ndarray) -> float:
        return sign * real_objective(x)

    method_raw = str(config.get("method", "SLSQP"))
    method_key = method_raw.lower()
    allowed_local = {"slsqp": "SLSQP", "trust-constr": "trust-constr", "l-bfgs-b": "L-BFGS-B"}
    if method_key not in set(allowed_local) | {"differential_evolution", "dual_annealing"}:
        raise ValueError("method 仅支持 SLSQP、trust-constr、L-BFGS-B、differential_evolution、dual_annealing。")

    history_rows: list[dict[str, Any]] = []
    seed = int(config.get("seed", 2026))
    rng = np.random.default_rng(seed)
    options = dict(config.get("options", {}))
    successful_results: list[Any] = []
    messages: list[str] = []

    if method_key in allowed_local:
        starts = max(1, int(config.get("multi_start", 1)))
        start_points = [x0]
        start_points.extend(rng.uniform(lower, upper) for _ in range(starts - 1))
        for run_index, start in enumerate(start_points):
            iteration = 0

            def callback(xk: np.ndarray, state: Any = None) -> bool:
                nonlocal iteration
                history_rows.append(
                    {"run": run_index, "iteration": iteration, "objective": real_objective(xk)}
                )
                iteration += 1
                return False

            result = minimize(
                internal_objective,
                start,
                method=allowed_local[method_key],
                bounds=bounds,
                constraints=constraints,
                callback=callback,
                options=options,
            )
            messages.append(f"run {run_index}: {result.message}")
            if result.success and np.all(np.isfinite(result.x)):
                successful_results.append(result)
                history_rows.append(
                    {"run": run_index, "iteration": iteration, "objective": real_objective(result.x)}
                )
    elif method_key == "differential_evolution":
        if any(isinstance(item, dict) for item in constraints):
            raise TypeError("differential_evolution 约束必须由用户模块返回 LinearConstraint/NonlinearConstraint。")
        iteration = 0

        def de_callback(xk: np.ndarray, convergence: float | None = None) -> bool:
            nonlocal iteration
            history_rows.append({"run": 0, "iteration": iteration, "objective": real_objective(xk)})
            iteration += 1
            return False

        result = differential_evolution(
            internal_objective,
            bounds,
            constraints=constraints,
            seed=seed,
            callback=de_callback,
            **options,
        )
        messages.append(str(result.message))
        if result.success:
            successful_results.append(result)
    else:
        if constraints:
            raise ValueError("dual_annealing 不支持一般约束；请改用边界惩罚目标或其他方法。")
        iteration = 0

        def da_callback(x: np.ndarray, f: float, context: int) -> bool:
            nonlocal iteration
            history_rows.append({"run": 0, "iteration": iteration, "objective": sign * float(f)})
            iteration += 1
            return False

        result = dual_annealing(
            internal_objective,
            bounds,
            seed=seed,
            callback=da_callback,
            **options,
        )
        messages.append(str(result.message))
        if result.success:
            successful_results.append(result)

    if not successful_results:
        raise RuntimeError("没有优化运行成功，终止消息：" + " | ".join(messages[-5:]))
    best = min(successful_results, key=lambda item: float(item.fun))
    optimum = np.asarray(best.x, dtype=float)
    objective_value = real_objective(optimum)
    violation = constraint_violation(constraints, optimum)
    if hasattr(module, "constraint_report"):
        constraint_report = module.constraint_report(optimum, params)
    else:
        constraint_report = {"max_violation": violation}

    history = pd.DataFrame(history_rows)
    if history.empty:
        history = pd.DataFrame([{"run": 0, "iteration": 0, "objective": objective_value}])
    history["global_iteration"] = np.arange(len(history))
    if direction == "minimize":
        history["best_so_far"] = history["objective"].cummin()
    else:
        history["best_so_far"] = history["objective"].cummax()

    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    result_path = output_dir / str(config.get("output", "optimization_result.csv"))
    history_path = output_dir / str(config.get("history_output", "optimization_history.csv"))
    summary_path = output_dir / str(config.get("summary", "optimization_summary.json"))
    units = config.get("units", {})
    result_frame = pd.DataFrame(
        {"variable": names, "optimal_value": optimum, "unit": [str(units.get(name, "")) for name in names]}
    )
    for path in (result_path, history_path):
        ensure_writable(path, overwrite=overwrite)
    result_frame.to_csv(result_path, index=False, encoding="utf-8-sig")
    history.to_csv(history_path, index=False, encoding="utf-8-sig")

    plot = config.get("plot", {})
    plt = configure_plotting()
    fig, ax = plt.subplots(figsize=tuple(plot.get("figsize", [7.2, 4.5])))
    ax.plot(history["global_iteration"], history["objective"], alpha=0.45, label="current")
    ax.plot(history["global_iteration"], history["best_so_far"], linewidth=2.0, label="best-so-far")
    ax.set_xlabel(str(plot.get("xlabel", "iteration")))
    ax.set_ylabel(str(plot.get("ylabel", "objective")))
    ax.set_title(str(plot.get("title", "优化收敛曲线")))
    ax.legend()
    if bool(plot.get("log_y", False)):
        ax.set_yscale("log")
    figure_path = output_dir / str(plot.get("output", "optimization_convergence.png"))
    save_figure(fig, figure_path, overwrite=overwrite, dpi=int(plot.get("dpi", 300)))
    plt.close(fig)

    summary = {
        "success": True,
        "method": method_raw,
        "direction": direction,
        "objective": objective_value,
        "variables": dict(zip(names, map(float, optimum))),
        "constraint_report": constraint_report,
        "successful_runs": len(successful_results),
        "seed": seed,
        "messages": messages,
        "result": str(result_path),
        "history": str(history_path),
        "figure": str(figure_path),
    }
    write_json(summary_path, summary, overwrite=overwrite)
    summary["summary"] = str(summary_path)
    return summary


if __name__ == "__main__":
    run_cli(
        description="运行局部、多起点或全局优化并输出收敛证明。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
