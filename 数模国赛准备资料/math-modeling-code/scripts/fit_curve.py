#!/usr/bin/env python3
"""对 CSV 数据执行线性、多项式、非线性或用户自定义曲线拟合。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from common import (
    configure_plotting,
    ensure_writable,
    load_user_module,
    output_directory,
    read_csv_with_fallback,
    resolve_path,
    run_cli,
    save_figure,
    write_json,
)


EXAMPLE_CONFIG = {
    "input": "data.csv",
    "x_column": "x",
    "y_column": "y",
    "model": {"type": "linear"},
    "multi_start": 8,
    "seed": 2026,
    "plot": {
        "title": "曲线拟合",
        "xlabel": "x / unit",
        "ylabel": "y / unit",
        "output": "curve_fit.png",
    },
    "output_dir": "outputs/fit_curve",
    "overwrite": False,
}


def builtin_model(model_type: str) -> tuple[Callable[..., np.ndarray], list[str], str]:
    if model_type == "exponential":
        return lambda x, a, b, c: a * np.exp(b * x) + c, ["a", "b", "c"], "y = a*exp(b*x) + c"
    if model_type == "power":
        return lambda x, a, b, c: a * np.power(x, b) + c, ["a", "b", "c"], "y = a*x^b + c"
    raise ValueError("非线性内置模型仅支持 exponential、power。")


def default_initial_guess(model_type: str, x: np.ndarray, y: np.ndarray) -> list[float]:
    y_span = max(float(np.ptp(y)), 1.0)
    x_span = max(float(np.ptp(x)), 1.0)
    if model_type == "exponential":
        return [y_span, 1.0 / x_span, float(np.nanmin(y))]
    if model_type == "power":
        return [y_span / x_span, 1.0, float(np.nanmin(y))]
    raise ValueError(model_type)


def fit_nonlinear(
    function: Callable[..., np.ndarray],
    x: np.ndarray,
    y: np.ndarray,
    p0: np.ndarray,
    lower: np.ndarray,
    upper: np.ndarray,
    *,
    starts: int,
    seed: int,
    maxfev: int,
) -> tuple[np.ndarray, np.ndarray, float, int]:
    """使用物理边界内的多起点 curve_fit，并返回残差平方和最小解。"""
    rng = np.random.default_rng(seed)
    candidates = [np.clip(p0, lower, upper)]
    for _ in range(max(1, starts) - 1):
        candidate = p0 + rng.normal(0.0, 0.35, size=p0.size) * np.maximum(np.abs(p0), 1.0)
        finite_both = np.isfinite(lower) & np.isfinite(upper)
        if finite_both.any():
            candidate[finite_both] = rng.uniform(lower[finite_both], upper[finite_both])
        candidate = np.maximum(candidate, np.where(np.isfinite(lower), lower + 1e-12, candidate))
        candidate = np.minimum(candidate, np.where(np.isfinite(upper), upper - 1e-12, candidate))
        candidates.append(candidate)

    best: tuple[np.ndarray, np.ndarray, float, int] | None = None
    errors: list[str] = []
    for index, candidate in enumerate(candidates):
        try:
            params, covariance = curve_fit(
                function,
                x,
                y,
                p0=candidate,
                bounds=(lower, upper),
                maxfev=maxfev,
            )
            residual_sum = float(np.sum((y - function(x, *params)) ** 2))
            if np.isfinite(residual_sum) and (best is None or residual_sum < best[2]):
                best = params, covariance, residual_sum, index
        except (RuntimeError, ValueError, FloatingPointError) as exc:
            errors.append(f"start {index}: {exc}")
    if best is None:
        raise RuntimeError("所有非线性拟合起点均失败：" + " | ".join(errors[-3:]))
    return best


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    for key in ("input", "x_column", "y_column"):
        if key not in config:
            raise KeyError(f"缺少 {key}。")
    input_path = resolve_path(config_path, config["input"])
    frame, encoding = read_csv_with_fallback(input_path, config.get("encoding"))
    x_column, y_column = str(config["x_column"]), str(config["y_column"])
    if x_column not in frame or y_column not in frame:
        raise KeyError("x_column 或 y_column 不存在。")
    clean = pd.DataFrame(
        {
            x_column: pd.to_numeric(frame[x_column], errors="coerce"),
            y_column: pd.to_numeric(frame[y_column], errors="coerce"),
        }
    ).dropna()
    if len(clean) < 3:
        raise ValueError("有效数值样本少于 3 个，无法可靠拟合。")
    x = clean[x_column].to_numpy(dtype=float)
    y = clean[y_column].to_numpy(dtype=float)
    model = config.get("model", {"type": "linear"})
    if not isinstance(model, dict):
        raise TypeError("model 必须是对象。")
    model_type = str(model.get("type", "linear")).lower()
    covariance: np.ndarray | None = None
    selected_start = 0

    if model_type == "linear":
        params, covariance = np.polyfit(x, y, deg=1, cov=True)
        parameter_names = ["slope", "intercept"]
        function = lambda values, slope, intercept: slope * values + intercept
        equation = "y = slope*x + intercept"
    elif model_type == "polynomial":
        degree = int(model.get("degree", 2))
        if degree < 1 or len(clean) <= degree:
            raise ValueError("polynomial.degree 必须 >=1 且小于有效样本数。")
        params, covariance = np.polyfit(x, y, deg=degree, cov=True)
        parameter_names = [f"c{degree - i}" for i in range(degree + 1)]
        function = lambda values, *coefficients: np.polyval(coefficients, values)
        equation = "y = " + " + ".join(
            f"c{degree - i}*x^{degree - i}" for i in range(degree + 1)
        )
    else:
        if model_type == "custom":
            if "module" not in model:
                raise KeyError("custom 模型需要 model.module。")
            module = load_user_module(config_path, str(model["module"]), name="fit")
            if not hasattr(module, "fit_function"):
                raise AttributeError("用户拟合模块必须定义 fit_function(x, *params)。")
            function = module.fit_function
            parameter_names = [str(name) for name in model.get("parameter_names", getattr(module, "parameter_names", []))]
            equation = str(model.get("equation", getattr(module, "equation", "custom fit_function")))
            if not parameter_names:
                raise ValueError("custom 模型必须提供 parameter_names。")
        else:
            function, parameter_names, equation = builtin_model(model_type)

        initial = model.get("initial_guess", default_initial_guess(model_type, x, y) if model_type != "custom" else None)
        if initial is None:
            raise ValueError("custom 非线性模型必须提供 initial_guess。")
        p0 = np.asarray(initial, dtype=float)
        if p0.size != len(parameter_names):
            raise ValueError("initial_guess 长度必须等于 parameter_names 长度。")
        bounds = model.get("bounds", [[-np.inf] * p0.size, [np.inf] * p0.size])
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ValueError("bounds 必须是 [lower, upper]。")
        lower, upper = np.asarray(bounds[0], dtype=float), np.asarray(bounds[1], dtype=float)
        if lower.shape != p0.shape or upper.shape != p0.shape or np.any(lower >= upper):
            raise ValueError("bounds 尺寸不匹配或存在 lower >= upper。")
        params, covariance, _, selected_start = fit_nonlinear(
            function,
            x,
            y,
            p0,
            lower,
            upper,
            starts=int(config.get("multi_start", 8)),
            seed=int(config.get("seed", 2026)),
            maxfev=int(model.get("maxfev", 20000)),
        )

    y_fit = np.asarray(function(x, *params), dtype=float)
    residuals = y - y_fit
    ss_res = float(np.sum(residuals**2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = None if ss_tot == 0 else float(1.0 - ss_res / ss_tot)
    rmse = float(np.sqrt(np.mean(residuals**2)))
    std_errors = np.sqrt(np.maximum(np.diag(covariance), 0.0)) if covariance is not None else np.full(len(params), np.nan)

    result_frame = pd.DataFrame(
        {"parameter": parameter_names, "estimate": params, "std_error": std_errors}
    )
    point_frame = clean.copy()
    point_frame["y_fit"] = y_fit
    point_frame["residual"] = residuals
    point_frame = point_frame.sort_values(x_column)

    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    parameter_path = output_dir / str(config.get("parameter_output", "fit_results.csv"))
    points_path = output_dir / str(config.get("points_output", "fitted_points.csv"))
    summary_path = output_dir / str(config.get("summary_output", "fit_summary.json"))
    for path in (parameter_path, points_path):
        ensure_writable(path, overwrite=overwrite)
    result_frame.to_csv(parameter_path, index=False, encoding="utf-8-sig")
    point_frame.to_csv(points_path, index=False, encoding="utf-8-sig")

    plot = config.get("plot", {})
    plt = configure_plotting()
    fig, (ax_fit, ax_residual) = plt.subplots(2, 1, figsize=tuple(plot.get("figsize", [7.2, 7.0])), sharex=True)
    ax_fit.scatter(x, y, s=24, alpha=0.75, label="data")
    x_smooth = np.linspace(float(np.min(x)), float(np.max(x)), int(plot.get("smooth_points", 800)))
    ax_fit.plot(x_smooth, function(x_smooth, *params), color="crimson", linewidth=2.0, label="fit")
    ax_fit.set_ylabel(str(plot.get("ylabel", y_column)))
    ax_fit.set_title(str(plot.get("title", "曲线拟合")))
    ax_fit.legend()
    ax_residual.axhline(0.0, color="black", linewidth=1.0)
    ax_residual.scatter(x, residuals, s=20, alpha=0.75)
    ax_residual.set_xlabel(str(plot.get("xlabel", x_column)))
    ax_residual.set_ylabel("residual")
    figure_path = output_dir / str(plot.get("output", "curve_fit.png"))
    save_figure(fig, figure_path, overwrite=overwrite, dpi=int(plot.get("dpi", 300)))
    plt.close(fig)

    summary = {
        "input": str(input_path),
        "encoding": encoding,
        "model_type": model_type,
        "equation": equation,
        "sample_size": int(len(clean)),
        "parameters": dict(zip(parameter_names, map(float, params))),
        "r_squared": r_squared,
        "rmse": rmse,
        "selected_start": int(selected_start),
        "parameter_output": str(parameter_path),
        "points_output": str(points_path),
        "figure": str(figure_path),
    }
    write_json(summary_path, summary, overwrite=overwrite)
    summary["summary"] = str(summary_path)
    return summary


if __name__ == "__main__":
    run_cli(
        description="拟合 CSV 中的二维数据并输出参数、指标、残差与学术图。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
