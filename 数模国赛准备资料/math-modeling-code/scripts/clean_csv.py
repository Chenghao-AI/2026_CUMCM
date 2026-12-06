#!/usr/bin/env python3
"""执行可追溯的 CSV 数值转换、缺失值、重复值与异常值处理。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd

from common import (
    ensure_writable,
    output_directory,
    read_csv_with_fallback,
    resolve_path,
    run_cli,
    write_json,
)


EXAMPLE_CONFIG = {
    "input": "data.csv",
    "encoding": None,
    "numeric_columns": ["time", "value"],
    "missing": {"method": "drop", "columns": ["time", "value"]},
    "duplicates": {"action": "keep"},
    "outliers": {
        "method": "iqr",
        "columns": ["value"],
        "threshold": 1.5,
        "action": "flag",
    },
    "output": "cleaned_data.csv",
    "report": "cleaning_summary.json",
    "output_dir": "outputs/clean_csv",
    "overwrite": False,
}


def validate_columns(frame: pd.DataFrame, columns: list[str], label: str) -> None:
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise KeyError(f"{label} 包含不存在的列：{', '.join(missing)}")


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    if "input" not in config:
        raise KeyError("缺少 input。")
    input_path = resolve_path(config_path, config["input"])
    frame, encoding = read_csv_with_fallback(input_path, config.get("encoding"))
    original_rows = len(frame)
    original_missing = {str(k): int(v) for k, v in frame.isna().sum().items()}
    report: dict[str, Any] = {
        "input": str(input_path),
        "encoding": encoding,
        "original_rows": int(original_rows),
        "original_columns": [str(column) for column in frame.columns],
        "original_missing": original_missing,
    }

    numeric_columns = config.get("numeric_columns", [])
    if not isinstance(numeric_columns, list):
        raise TypeError("numeric_columns 必须是列名列表。")
    numeric_columns = [str(column) for column in numeric_columns]
    validate_columns(frame, numeric_columns, "numeric_columns")
    conversion_failures: dict[str, int] = {}
    for column in numeric_columns:
        before = frame[column]
        converted = pd.to_numeric(before, errors="coerce")
        conversion_failures[column] = int((before.notna() & converted.isna()).sum())
        frame[column] = converted
    report["numeric_conversion_failures"] = conversion_failures

    duplicate_config = config.get("duplicates", {"action": "keep"})
    duplicate_action = str(duplicate_config.get("action", "keep")).lower()
    duplicate_mask = frame.duplicated(keep=False)
    report["duplicate_rows"] = int(duplicate_mask.sum())
    if duplicate_action == "remove":
        frame = frame.drop_duplicates().copy()
    elif duplicate_action == "flag":
        frame["is_duplicate"] = duplicate_mask
    elif duplicate_action != "keep":
        raise ValueError("duplicates.action 仅支持 keep、flag、remove。")

    missing_config = config.get("missing", {"method": "drop"})
    missing_method = str(missing_config.get("method", "drop")).lower()
    missing_columns = [str(c) for c in missing_config.get("columns", numeric_columns)]
    validate_columns(frame, missing_columns, "missing.columns")
    rows_before_missing = len(frame)
    if missing_method == "drop":
        frame = frame.dropna(subset=missing_columns).copy()
    elif missing_method in {"mean", "median", "zero"}:
        for column in missing_columns:
            if not pd.api.types.is_numeric_dtype(frame[column]):
                raise TypeError(f"{missing_method} 只能用于数值列：{column}")
            if missing_method == "mean":
                fill_value = frame[column].mean()
            elif missing_method == "median":
                fill_value = frame[column].median()
            else:
                fill_value = 0.0
            frame[column] = frame[column].fillna(fill_value)
    elif missing_method == "interpolate":
        frame[missing_columns] = frame[missing_columns].interpolate(
            method=str(missing_config.get("interpolation", "linear")),
            limit_direction="both",
        )
    elif missing_method != "keep":
        raise ValueError("missing.method 仅支持 drop、mean、median、zero、interpolate、keep。")
    report["rows_removed_for_missing"] = int(rows_before_missing - len(frame))

    outlier_config = config.get("outliers", {"method": "none"})
    outlier_method = str(outlier_config.get("method", "none")).lower()
    outlier_action = str(outlier_config.get("action", "flag")).lower()
    outlier_columns = [str(c) for c in outlier_config.get("columns", numeric_columns)]
    validate_columns(frame, outlier_columns, "outliers.columns")
    all_outliers = pd.Series(False, index=frame.index)
    bounds: dict[str, dict[str, float | None]] = {}
    if outlier_method != "none":
        for column in outlier_columns:
            series = frame[column]
            if not pd.api.types.is_numeric_dtype(series):
                raise TypeError(f"异常值检测只能用于数值列：{column}")
            if outlier_method == "iqr":
                threshold = float(outlier_config.get("threshold", 1.5))
                q1, q3 = series.quantile([0.25, 0.75])
                spread = q3 - q1
                lower, upper = float(q1 - threshold * spread), float(q3 + threshold * spread)
            elif outlier_method == "zscore":
                threshold = float(outlier_config.get("threshold", 3.0))
                mean, std = float(series.mean()), float(series.std(ddof=0))
                lower, upper = (mean - threshold * std, mean + threshold * std) if std > 0 else (-np.inf, np.inf)
            else:
                raise ValueError("outliers.method 仅支持 none、iqr、zscore。")
            mask = series.notna() & ((series < lower) | (series > upper))
            all_outliers |= mask
            bounds[column] = {
                "lower": None if not np.isfinite(lower) else lower,
                "upper": None if not np.isfinite(upper) else upper,
            }
            if outlier_action == "flag":
                frame[f"outlier_{column}"] = mask
            elif outlier_action == "clip":
                frame[column] = series.clip(lower=lower, upper=upper)
            elif outlier_action != "remove":
                raise ValueError("outliers.action 仅支持 flag、clip、remove。")
        if outlier_action == "remove":
            frame = frame.loc[~all_outliers].copy()
    report["outlier_method"] = outlier_method
    report["outlier_rows"] = int(all_outliers.sum())
    report["outlier_bounds"] = bounds
    report["final_rows"] = int(len(frame))
    report["final_missing"] = {str(k): int(v) for k, v in frame.isna().sum().items()}

    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    output_path = output_dir / str(config.get("output", "cleaned_data.csv"))
    report_path = output_dir / str(config.get("report", "cleaning_summary.json"))
    ensure_writable(output_path, overwrite=overwrite)
    frame.to_csv(output_path, index=False, encoding="utf-8-sig")
    report.update({"output": str(output_path), "report": str(report_path)})
    write_json(report_path, report, overwrite=overwrite)
    return report


if __name__ == "__main__":
    run_cli(
        description="清洗 CSV 并输出可追溯报告。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
