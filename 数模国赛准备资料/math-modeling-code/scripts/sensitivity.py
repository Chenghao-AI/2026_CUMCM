#!/usr/bin/env python3
"""通过用户模型 evaluate(params) 执行一次一因子灵敏度分析。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd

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
    "model_module": "sensitivity_model.py",
    "baseline": {"mass": 10.0, "drag": 0.25},
    "parameters": ["mass", "drag"],
    "perturbations": [-0.1, -0.05, 0.05, 0.1],
    "parameter_settings": {
        "mass": {"mode": "relative", "bounds": [0.1, 100.0]},
        "drag": {"mode": "relative", "bounds": [0.0, 2.0]},
    },
    "plot": {"observable": "response", "title": "灵敏度龙卷风图", "output": "sensitivity_tornado.png"},
    "output_dir": "outputs/sensitivity",
    "overwrite": False,
}


def normalize_outputs(value: Any) -> dict[str, float]:
    if isinstance(value, Mapping):
        outputs = {str(key): float(item) for key, item in value.items()}
    else:
        outputs = {"response": float(value)}
    if not outputs or not all(np.isfinite(item) for item in outputs.values()):
        raise FloatingPointError("evaluate(params) 必须返回有限数值或非空数值映射。")
    return outputs


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    for key in ("model_module", "baseline"):
        if key not in config:
            raise KeyError(f"缺少 {key}。")
    module = load_user_module(config_path, str(config["model_module"]), name="sensitivity")
    if not hasattr(module, "evaluate"):
        raise AttributeError("灵敏度用户模块必须定义 evaluate(params)。")
    baseline = dict(config["baseline"])
    parameters = [str(name) for name in config.get("parameters", baseline.keys())]
    missing = [name for name in parameters if name not in baseline]
    if missing:
        raise KeyError(f"parameters 不在 baseline 中：{', '.join(missing)}")
    baseline_outputs = normalize_outputs(module.evaluate(dict(baseline)))
    default_steps = [float(step) for step in config.get("perturbations", [-0.1, -0.05, 0.05, 0.1])]
    if not default_steps or any(step == 0 for step in default_steps):
        raise ValueError("perturbations 必须是非零数值列表。")
    settings = config.get("parameter_settings", {})
    rows: list[dict[str, Any]] = []

    for name in parameters:
        base_value = float(baseline[name])
        setting = dict(settings.get(name, {}))
        mode = str(setting.get("mode", "relative")).lower()
        steps = [float(step) for step in setting.get("steps", default_steps)]
        if mode == "relative" and base_value == 0:
            raise ValueError(f"参数 {name} 的基准值为 0，必须配置 mode=absolute 与绝对扰动。")
        if mode not in {"relative", "absolute"}:
            raise ValueError(f"参数 {name} 的 mode 仅支持 relative 或 absolute。")
        bounds = setting.get("bounds")
        for step in steps:
            value = base_value * (1.0 + step) if mode == "relative" else base_value + step
            if bool(setting.get("integer", False)):
                value = float(round(value))
            if bounds is not None and not float(bounds[0]) <= value <= float(bounds[1]):
                raise ValueError(f"参数 {name} 扰动后为 {value}，超出 bounds={bounds}。")
            perturbed = dict(baseline)
            perturbed[name] = value
            outputs = normalize_outputs(module.evaluate(perturbed))
            if set(outputs) != set(baseline_outputs):
                raise ValueError("evaluate 在不同扰动下返回了不一致的观测量集合。")
            actual_relative_parameter_change = None if base_value == 0 else (value - base_value) / base_value
            for observable, output_value in outputs.items():
                baseline_output = baseline_outputs[observable]
                absolute_change = output_value - baseline_output
                relative_change = None if baseline_output == 0 else absolute_change / baseline_output
                sensitivity = None
                if actual_relative_parameter_change not in (None, 0) and relative_change is not None:
                    sensitivity = relative_change / actual_relative_parameter_change
                rows.append(
                    {
                        "parameter": name,
                        "mode": mode,
                        "requested_perturbation": step,
                        "baseline_parameter": base_value,
                        "parameter_value": value,
                        "relative_parameter_change": actual_relative_parameter_change,
                        "observable": observable,
                        "baseline_output": baseline_output,
                        "output_value": output_value,
                        "absolute_change": absolute_change,
                        "relative_change": relative_change,
                        "sensitivity_coefficient": sensitivity,
                    }
                )

    results = pd.DataFrame(rows)
    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    data_path = output_dir / str(config.get("output", "sensitivity_results.csv"))
    summary_path = output_dir / str(config.get("summary", "sensitivity_summary.json"))
    ensure_writable(data_path, overwrite=overwrite)
    results.to_csv(data_path, index=False, encoding="utf-8-sig")

    plot = config.get("plot", {})
    observable = str(plot.get("observable", next(iter(baseline_outputs))))
    selected = results.loc[results["observable"] == observable].copy()
    if selected.empty:
        raise KeyError(f"plot.observable 不存在：{observable}")
    metric = "relative_change" if selected["relative_change"].notna().all() else "absolute_change"
    spans = selected.groupby("parameter")[metric].agg(["min", "max"])
    spans["impact"] = spans["max"] - spans["min"]
    spans = spans.sort_values("impact")

    plt = configure_plotting()
    fig, ax = plt.subplots(figsize=tuple(plot.get("figsize", [7.6, max(4.2, 0.55 * len(spans) + 1.5)])))
    positions = np.arange(len(spans))
    ax.barh(positions, spans["min"], color="#3B82F6", alpha=0.85, label="minimum perturbation response")
    ax.barh(positions, spans["max"], color="#EF4444", alpha=0.85, label="maximum perturbation response")
    ax.axvline(0.0, color="black", linewidth=1.0)
    ax.set_yticks(positions, spans.index)
    ax.set_xlabel("relative output change" if metric == "relative_change" else "absolute output change")
    ax.set_title(str(plot.get("title", f"{observable} 灵敏度龙卷风图")))
    ax.legend()
    figure_path = output_dir / str(plot.get("output", "sensitivity_tornado.png"))
    save_figure(fig, figure_path, overwrite=overwrite, dpi=int(plot.get("dpi", 300)))
    plt.close(fig)

    summary = {
        "baseline": baseline,
        "baseline_outputs": baseline_outputs,
        "parameters": parameters,
        "observable_for_plot": observable,
        "plot_metric": metric,
        "rows": int(len(results)),
        "data": str(data_path),
        "figure": str(figure_path),
    }
    write_json(summary_path, summary, overwrite=overwrite)
    summary["summary"] = str(summary_path)
    return summary


if __name__ == "__main__":
    run_cli(
        description="运行 OAT 灵敏度分析并输出系数表与龙卷风图。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
