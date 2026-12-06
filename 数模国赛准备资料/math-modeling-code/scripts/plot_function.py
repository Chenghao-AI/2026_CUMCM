#!/usr/bin/env python3
"""根据受限数学表达式绘制 1D 曲线或 2D 标量场。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd

from common import (
    configure_plotting,
    ensure_writable,
    expression_function,
    output_directory,
    run_cli,
    save_figure,
)


EXAMPLE_CONFIG = {
    "mode": "1d",
    "variables": ["x"],
    "expressions": [
        {"expression": "sin(x)", "label": "sin(x)"},
        {"expression": "cos(x)", "label": "cos(x)"},
    ],
    "domain": {"x": [-6.283185307, 6.283185307, 1200]},
    "plot": {
        "title": "函数曲线",
        "xlabel": "x / rad",
        "ylabel": "f(x)",
        "output": "function_plot.png",
    },
    "data_output": "function_values.csv",
    "output_dir": "outputs/plot_function",
    "overwrite": False,
}


def parse_axis(domain: Mapping[str, Any], name: str) -> tuple[float, float, int]:
    """解析 [min, max, points] 或对象形式的坐标范围。"""
    if name not in domain:
        raise KeyError(f"domain 缺少变量 {name!r}")
    spec = domain[name]
    if isinstance(spec, list) and len(spec) == 3:
        lower, upper, points = spec
    elif isinstance(spec, dict):
        lower, upper, points = spec.get("min"), spec.get("max"), spec.get("points")
    else:
        raise TypeError(f"domain.{name} 必须是 [min, max, points] 或对象。")
    lower, upper, points = float(lower), float(upper), int(points)
    if not lower < upper or points < 2:
        raise ValueError(f"domain.{name} 必须满足 min < max 且 points >= 2。")
    return lower, upper, points


def normalize_expression(item: Any, index: int) -> tuple[str, str]:
    if isinstance(item, str):
        return item, item
    if not isinstance(item, dict) or "expression" not in item:
        raise TypeError(f"expressions[{index}] 必须是字符串或含 expression 的对象。")
    expression = str(item["expression"])
    return expression, str(item.get("label", expression))


def real_finite(values: Any, shape: tuple[int, ...]) -> np.ndarray:
    """广播标量并把显著复数结果标为 NaN。"""
    array = np.asarray(values)
    if array.ndim == 0:
        array = np.full(shape, array)
    else:
        array = np.broadcast_to(array, shape).copy()
    if np.iscomplexobj(array):
        invalid = np.abs(array.imag) > 1e-12
        array = array.real.astype(float)
        array[invalid] = np.nan
    return np.asarray(array, dtype=float)


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    mode = str(config.get("mode", "1d")).lower()
    expressions = config.get("expressions")
    if not isinstance(expressions, list) or not expressions:
        raise ValueError("expressions 必须是非空列表。")
    domain = config.get("domain")
    if not isinstance(domain, dict):
        raise TypeError("domain 必须是对象。")
    plot = config.get("plot", {})
    if not isinstance(plot, dict):
        raise TypeError("plot 必须是对象。")

    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    figure_path = output_dir / str(plot.get("output", "function_plot.png"))
    data_path = output_dir / str(config.get("data_output", "function_values.csv"))
    plt = configure_plotting()

    if mode == "1d":
        variables = config.get("variables", ["x"])
        if not isinstance(variables, list) or len(variables) != 1:
            raise ValueError("1d 模式要求 variables 恰含一个变量。")
        variable = str(variables[0])
        lower, upper, points = parse_axis(domain, variable)
        x = np.linspace(lower, upper, points)
        frame: dict[str, Any] = {variable: x}
        fig, ax = plt.subplots(figsize=tuple(plot.get("figsize", [7.2, 4.5])))
        labels: set[str] = set()
        for index, item in enumerate(expressions):
            expression, label = normalize_expression(item, index)
            if label in labels:
                raise ValueError(f"表达式标签重复：{label}")
            labels.add(label)
            _, function = expression_function(expression, [variable])
            with np.errstate(all="ignore"):
                y = real_finite(function(x), x.shape)
            y[~np.isfinite(y)] = np.nan
            frame[label] = y
            ax.plot(x, y, label=label, linewidth=float(plot.get("linewidth", 1.8)))
        ax.set_xlabel(str(plot.get("xlabel", variable)))
        ax.set_ylabel(str(plot.get("ylabel", "f(x)")))
        ax.set_title(str(plot.get("title", "函数曲线")))
        ax.legend()
        ax.grid(True, alpha=0.3)
        data = pd.DataFrame(frame)

    elif mode == "2d":
        variables = config.get("variables", ["x", "y"])
        if not isinstance(variables, list) or len(variables) != 2:
            raise ValueError("2d 模式要求 variables 恰含两个变量。")
        if len(expressions) != 1:
            raise ValueError("2d 模式目前一次绘制一个标量表达式。")
        x_name, y_name = map(str, variables)
        x_min, x_max, nx = parse_axis(domain, x_name)
        y_min, y_max, ny = parse_axis(domain, y_name)
        x = np.linspace(x_min, x_max, nx)
        y = np.linspace(y_min, y_max, ny)
        xx, yy = np.meshgrid(x, y, indexing="xy")
        expression, label = normalize_expression(expressions[0], 0)
        _, function = expression_function(expression, [x_name, y_name])
        with np.errstate(all="ignore"):
            zz = real_finite(function(xx, yy), xx.shape)
        zz[~np.isfinite(zz)] = np.nan
        kind = str(plot.get("kind", "contourf")).lower()
        if kind == "surface":
            fig = plt.figure(figsize=tuple(plot.get("figsize", [7.5, 5.5])))
            ax = fig.add_subplot(111, projection="3d")
            artist = ax.plot_surface(xx, yy, zz, cmap=str(plot.get("cmap", "viridis")), linewidth=0)
            ax.set_zlabel(str(plot.get("zlabel", label)))
            z_span = float(np.nanmax(zz) - np.nanmin(zz))
            ax.set_box_aspect((np.ptp(x), np.ptp(y), max(z_span, 1e-12)))
        else:
            fig, ax = plt.subplots(figsize=tuple(plot.get("figsize", [7.2, 5.4])))
            levels = int(plot.get("levels", 40))
            artist = ax.contourf(xx, yy, zz, levels=levels, cmap=str(plot.get("cmap", "viridis")))
        fig.colorbar(artist, ax=ax, label=str(plot.get("colorbar_label", label)))
        ax.set_xlabel(str(plot.get("xlabel", x_name)))
        ax.set_ylabel(str(plot.get("ylabel", y_name)))
        ax.set_title(str(plot.get("title", label)))
        data = pd.DataFrame({x_name: xx.ravel(), y_name: yy.ravel(), label: zz.ravel()})
    else:
        raise ValueError("mode 仅支持 1d 或 2d。")

    ensure_writable(data_path, overwrite=overwrite)
    data.to_csv(data_path, index=False, encoding="utf-8-sig")
    save_figure(fig, figure_path, overwrite=overwrite, dpi=int(plot.get("dpi", 300)))
    plt.close(fig)
    return {
        "mode": mode,
        "rows": int(len(data)),
        "data": str(data_path),
        "figure": str(figure_path),
    }


if __name__ == "__main__":
    run_cli(
        description="绘制 1D/2D 数学函数并导出采样数据。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
