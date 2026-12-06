#!/usr/bin/env python3
"""分块、向量化蒙特卡洛模拟，支持常见分布、相关性与可靠性指标。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping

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
    "model_module": "monte_carlo_model.py",
    "params": {},
    "sample_size": 10000,
    "seed": 2026,
    "chunk_size": 50000,
    "variables": [
        {"name": "load", "distribution": "normal", "mean": 100.0, "std": 10.0, "bounds": [0.0, None]},
        {"name": "strength", "distribution": "uniform", "low": 120.0, "high": 180.0},
    ],
    "bound_strategy": "resample",
    "failure": {"observable": "margin", "operator": "<", "threshold": 0.0},
    "save_samples": False,
    "plot": {"observable": "margin", "title": "蒙特卡洛输出分布", "output": "monte_carlo_distribution.png"},
    "output_dir": "outputs/monte_carlo",
    "overwrite": False,
}


def distribution_sampler(spec: Mapping[str, Any]) -> Callable[[np.random.Generator, int], np.ndarray]:
    distribution = str(spec.get("distribution", "normal")).lower()
    if distribution == "normal":
        mean, std = float(spec["mean"]), float(spec["std"])
        if std <= 0:
            raise ValueError("normal.std 必须为正数。")
        return lambda rng, size: rng.normal(mean, std, size)
    if distribution == "uniform":
        low, high = float(spec["low"]), float(spec["high"])
        if not low < high:
            raise ValueError("uniform 要求 low < high。")
        return lambda rng, size: rng.uniform(low, high, size)
    if distribution == "poisson":
        lam = float(spec["lam"])
        if lam <= 0:
            raise ValueError("poisson.lam 必须为正数。")
        return lambda rng, size: rng.poisson(lam, size).astype(float)
    if distribution == "lognormal":
        mean, sigma = float(spec["mean"]), float(spec["sigma"])
        if sigma <= 0:
            raise ValueError("lognormal.sigma 必须为正数。")
        return lambda rng, size: rng.lognormal(mean, sigma, size)
    if distribution == "triangular":
        left, mode, right = float(spec["left"]), float(spec["mode"]), float(spec["right"])
        if not left <= mode <= right or left == right:
            raise ValueError("triangular 要求 left <= mode <= right 且 left < right。")
        return lambda rng, size: rng.triangular(left, mode, right, size)
    raise ValueError("distribution 仅支持 normal、uniform、poisson、lognormal、triangular。")


def bounded_sample(
    spec: Mapping[str, Any],
    sampler: Callable[[np.random.Generator, int], np.ndarray],
    rng: np.random.Generator,
    size: int,
    default_strategy: str,
) -> tuple[np.ndarray, int]:
    values = np.asarray(sampler(rng, size), dtype=float)
    bounds = spec.get("bounds")
    if bounds is None:
        return values, 0
    lower = -np.inf if bounds[0] is None else float(bounds[0])
    upper = np.inf if bounds[1] is None else float(bounds[1])
    if lower >= upper:
        raise ValueError(f"变量 {spec['name']} 的 bounds 必须满足 lower < upper。")
    invalid = (values < lower) | (values > upper)
    affected = int(invalid.sum())
    strategy = str(spec.get("bound_strategy", default_strategy)).lower()
    if strategy == "clip":
        return np.clip(values, lower, upper), affected
    if strategy != "resample":
        raise ValueError("bound_strategy 仅支持 resample 或 clip。")
    attempts = 0
    while invalid.any() and attempts < 100:
        values[invalid] = sampler(rng, int(invalid.sum()))
        invalid = (values < lower) | (values > upper)
        attempts += 1
    if invalid.any():
        raise RuntimeError(f"变量 {spec['name']} 在 100 次重采样后仍无法满足边界。")
    return values, affected


def normalize_outputs(value: Any, size: int) -> dict[str, np.ndarray]:
    if isinstance(value, Mapping):
        outputs = {str(name): np.asarray(values, dtype=float) for name, values in value.items()}
    else:
        outputs = {"response": np.asarray(value, dtype=float)}
    normalized: dict[str, np.ndarray] = {}
    for name, values in outputs.items():
        if values.ndim == 0:
            values = np.full(size, values)
        values = np.ravel(values)
        if values.size != size or not np.all(np.isfinite(values)):
            raise ValueError(f"模型输出 {name} 必须是长度为 {size} 的有限向量。")
        normalized[name] = values
    if not normalized:
        raise ValueError("模型未返回任何观测量。")
    return normalized


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    if "model_module" not in config or "variables" not in config:
        raise KeyError("缺少 model_module 或 variables。")
    module = load_user_module(config_path, str(config["model_module"]), name="monte_carlo")
    if not hasattr(module, "evaluate"):
        raise AttributeError("蒙特卡洛用户模块必须定义向量化 evaluate(samples, params)。")
    variable_specs = config["variables"]
    if not isinstance(variable_specs, list) or not variable_specs:
        raise ValueError("variables 必须是非空对象列表。")
    names = [str(spec["name"]) for spec in variable_specs]
    if len(set(names)) != len(names):
        raise ValueError("variables.name 不能重复。")
    sample_size = int(config.get("sample_size", 10000))
    if sample_size < 10000 and not bool(config.get("allow_small_sample", False)):
        raise ValueError("sample_size 默认必须 >= 10000；仅测试时可显式设置 allow_small_sample=true。")
    if sample_size < 2:
        raise ValueError("sample_size 必须 >= 2。")
    chunk_size = max(1, int(config.get("chunk_size", min(sample_size, 50000))))
    seed = int(config.get("seed", 2026))
    rng = np.random.default_rng(seed)
    params = config.get("params", {})
    default_strategy = str(config.get("bound_strategy", "resample"))
    correlation = config.get("correlation")
    samplers = [distribution_sampler(spec) for spec in variable_specs]
    output_chunks: dict[str, list[np.ndarray]] = {}
    input_chunks: dict[str, list[np.ndarray]] = {name: [] for name in names}
    affected_bounds = {name: 0 for name in names}

    if correlation is not None:
        if any(str(spec.get("distribution", "normal")).lower() != "normal" for spec in variable_specs):
            raise ValueError("correlation 目前仅支持全部变量均为正态分布。")
        if default_strategy == "resample" or any(str(spec.get("bound_strategy", default_strategy)) == "resample" for spec in variable_specs):
            if any(spec.get("bounds") is not None for spec in variable_specs):
                raise ValueError("相关正态变量带 bounds 时请使用 bound_strategy=clip，以免破坏相关结构。")
        correlation_matrix = np.asarray(correlation, dtype=float)
        if correlation_matrix.shape != (len(names), len(names)):
            raise ValueError("correlation 必须是变量数对应的方阵。")
        if not np.allclose(correlation_matrix, correlation_matrix.T, atol=1e-10):
            raise ValueError("correlation 必须对称。")
        eigenvalues = np.linalg.eigvalsh(correlation_matrix)
        if np.min(eigenvalues) < -1e-10 or not np.allclose(np.diag(correlation_matrix), 1.0):
            raise ValueError("correlation 必须半正定且对角线为 1。")
        means = np.asarray([float(spec["mean"]) for spec in variable_specs])
        stds = np.asarray([float(spec["std"]) for spec in variable_specs])
        covariance = np.outer(stds, stds) * correlation_matrix
    else:
        correlation_matrix = None
        means = stds = covariance = None

    for start in range(0, sample_size, chunk_size):
        size = min(chunk_size, sample_size - start)
        if correlation_matrix is not None:
            matrix = rng.multivariate_normal(means, covariance, size=size)
            samples = {}
            for index, (name, spec) in enumerate(zip(names, variable_specs)):
                values = matrix[:, index]
                bounds = spec.get("bounds")
                if bounds is not None:
                    lower = -np.inf if bounds[0] is None else float(bounds[0])
                    upper = np.inf if bounds[1] is None else float(bounds[1])
                    invalid = (values < lower) | (values > upper)
                    affected_bounds[name] += int(invalid.sum())
                    values = np.clip(values, lower, upper)
                samples[name] = values
        else:
            samples = {}
            for name, spec, sampler in zip(names, variable_specs, samplers):
                values, affected = bounded_sample(spec, sampler, rng, size, default_strategy)
                samples[name] = values
                affected_bounds[name] += affected
        outputs = normalize_outputs(module.evaluate(samples, params), size)
        if output_chunks and set(outputs) != set(output_chunks):
            raise ValueError("模型在不同分块返回了不一致的观测量集合。")
        for name, values in outputs.items():
            output_chunks.setdefault(name, []).append(values)
        if bool(config.get("save_samples", False)):
            for name, values in samples.items():
                input_chunks[name].append(np.asarray(values))

    outputs = {name: np.concatenate(chunks) for name, chunks in output_chunks.items()}
    failure = config.get("failure")
    failure_probability: float | None = None
    failure_mask: np.ndarray | None = None
    if failure is not None:
        observable = str(failure["observable"])
        if observable not in outputs:
            raise KeyError(f"failure.observable 不存在：{observable}")
        threshold = float(failure["threshold"])
        operator = str(failure.get("operator", "<"))
        operations = {
            "<": np.less,
            "<=": np.less_equal,
            ">": np.greater,
            ">=": np.greater_equal,
        }
        if operator not in operations:
            raise ValueError("failure.operator 仅支持 <、<=、>、>=。")
        failure_mask = operations[operator](outputs[observable], threshold)
        failure_probability = float(np.mean(failure_mask))

    summary_rows: list[dict[str, Any]] = []
    for name, values in outputs.items():
        mean = float(np.mean(values))
        std = float(np.std(values, ddof=1))
        q025, median, q975 = np.quantile(values, [0.025, 0.5, 0.975])
        half_width = 1.96 * std / np.sqrt(sample_size)
        summary_rows.append(
            {
                "observable": name,
                "sample_size": sample_size,
                "mean": mean,
                "variance": float(np.var(values, ddof=1)),
                "std": std,
                "median": float(median),
                "percentile_2_5": float(q025),
                "percentile_97_5": float(q975),
                "mean_ci_95_lower": mean - half_width,
                "mean_ci_95_upper": mean + half_width,
                "failure_probability": failure_probability if failure and str(failure["observable"]) == name else None,
            }
        )
    summary_frame = pd.DataFrame(summary_rows)

    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    summary_path = output_dir / str(config.get("output", "monte_carlo_summary.csv"))
    metadata_path = output_dir / str(config.get("metadata", "monte_carlo_metadata.json"))
    ensure_writable(summary_path, overwrite=overwrite)
    summary_frame.to_csv(summary_path, index=False, encoding="utf-8-sig")
    samples_path: Path | None = None
    if bool(config.get("save_samples", False)):
        samples_path = output_dir / str(config.get("samples_output", "monte_carlo_samples.csv"))
        ensure_writable(samples_path, overwrite=overwrite)
        sample_frame = pd.DataFrame({name: np.concatenate(chunks) for name, chunks in input_chunks.items()})
        for name, values in outputs.items():
            sample_frame[f"output_{name}"] = values
        if failure_mask is not None:
            sample_frame["is_failure"] = failure_mask
        sample_frame.to_csv(samples_path, index=False, encoding="utf-8-sig")

    plot = config.get("plot", {})
    observable = str(plot.get("observable", next(iter(outputs))))
    if observable not in outputs:
        raise KeyError(f"plot.observable 不存在：{observable}")
    values = outputs[observable]
    plt = configure_plotting()
    import seaborn as sns

    fig, ax = plt.subplots(figsize=tuple(plot.get("figsize", [7.4, 4.8])))
    ax.hist(values, bins=int(plot.get("bins", 50)), density=True, alpha=0.55, edgecolor="white", label="histogram")
    if np.unique(values).size > min(30, max(5, sample_size // 100)):
        sns.kdeplot(x=values, ax=ax, linewidth=2.0, label="KDE")
    mean = float(np.mean(values))
    q025, q975 = np.quantile(values, [0.025, 0.975])
    ax.axvline(mean, color="crimson", linewidth=1.8, label="mean")
    ax.axvspan(q025, q975, color="gray", alpha=0.15, label="2.5%-97.5% interval")
    if failure is not None and str(failure["observable"]) == observable:
        ax.axvline(float(failure["threshold"]), color="black", linestyle="--", label="failure threshold")
    ax.set_xlabel(str(plot.get("xlabel", observable)))
    ax.set_ylabel("density")
    ax.set_title(str(plot.get("title", "蒙特卡洛输出分布")))
    ax.legend()
    figure_path = output_dir / str(plot.get("output", "monte_carlo_distribution.png"))
    save_figure(fig, figure_path, overwrite=overwrite, dpi=int(plot.get("dpi", 300)))
    plt.close(fig)

    metadata = {
        "sample_size": sample_size,
        "seed": seed,
        "chunk_size": chunk_size,
        "variables": variable_specs,
        "correlation": correlation,
        "affected_by_bounds": affected_bounds,
        "failure": failure,
        "failure_probability": failure_probability,
        "summary": str(summary_path),
        "samples": None if samples_path is None else str(samples_path),
        "figure": str(figure_path),
    }
    write_json(metadata_path, metadata, overwrite=overwrite)
    metadata["metadata"] = str(metadata_path)
    return metadata


if __name__ == "__main__":
    run_cli(
        description="运行分块向量化蒙特卡洛模拟并输出统计量与分布图。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
