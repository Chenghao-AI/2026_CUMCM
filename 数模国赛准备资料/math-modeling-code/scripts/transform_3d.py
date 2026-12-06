#!/usr/bin/env python3
"""对 CSV 点云执行三维刚体坐标变换并验证逆变换误差。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation

from common import (
    configure_plotting,
    ensure_writable,
    output_directory,
    read_csv_with_fallback,
    resolve_path,
    run_cli,
    save_figure,
    write_json,
)


EXAMPLE_CONFIG = {
    "input": "points.csv",
    "columns": {"x": "x", "y": "y", "z": "z"},
    "rotation": {"type": "euler", "order": "zyx", "angles": [30.0, 10.0, 0.0], "degrees": True},
    "translation": [1.0, 2.0, 0.5],
    "convention": "active",
    "unit": "m",
    "output": "transformed_coordinates.csv",
    "plot": {"title": "三维坐标变换", "output": "transformed_coordinates.png"},
    "output_dir": "outputs/transform_3d",
    "overwrite": False,
}


def rotation_matrix(config: Mapping[str, Any]) -> np.ndarray:
    kind = str(config.get("type", "euler")).lower()
    if kind == "euler":
        order = str(config.get("order", "zyx"))
        angles = np.asarray(config.get("angles", []), dtype=float)
        if angles.size != len(order):
            raise ValueError("Euler angles 数量必须与 order 长度一致。")
        matrix = Rotation.from_euler(order, angles, degrees=bool(config.get("degrees", True))).as_matrix()
    elif kind == "quaternion":
        quaternion = np.asarray(config.get("values", []), dtype=float)
        if quaternion.shape != (4,) or np.linalg.norm(quaternion) == 0:
            raise ValueError("四元数必须按 [x, y, z, w] 提供四个非全零数。")
        matrix = Rotation.from_quat(quaternion / np.linalg.norm(quaternion)).as_matrix()
    elif kind == "matrix":
        matrix = np.asarray(config.get("values"), dtype=float)
        if matrix.shape != (3, 3):
            raise ValueError("rotation.values 必须是 3x3 矩阵。")
    else:
        raise ValueError("rotation.type 仅支持 euler、quaternion、matrix。")
    orthogonality_error = float(np.linalg.norm(matrix.T @ matrix - np.eye(3), ord=np.inf))
    determinant = float(np.linalg.det(matrix))
    if orthogonality_error > 1e-8 or abs(determinant - 1.0) > 1e-8:
        raise ValueError(
            f"旋转矩阵无效：orthogonality_error={orthogonality_error:.3g}, det={determinant:.6g}"
        )
    return matrix


def run(config: dict[str, Any], config_path: Path) -> Mapping[str, Any]:
    if "input" not in config:
        raise KeyError("缺少 input。")
    input_path = resolve_path(config_path, config["input"])
    frame, encoding = read_csv_with_fallback(input_path, config.get("encoding"))
    columns = config.get("columns", {"x": "x", "y": "y", "z": "z"})
    source_columns = [str(columns[axis]) for axis in ("x", "y", "z")]
    missing = [column for column in source_columns if column not in frame]
    if missing:
        raise KeyError(f"输入点云缺少列：{', '.join(missing)}")
    points = frame[source_columns].apply(pd.to_numeric, errors="coerce")
    valid = points.notna().all(axis=1)
    dropped = int((~valid).sum())
    frame = frame.loc[valid].copy()
    points_array = points.loc[valid].to_numpy(dtype=float)
    if len(points_array) == 0:
        raise ValueError("没有有效三维坐标。")

    matrix = rotation_matrix(config.get("rotation", {}))
    translation = np.asarray(config.get("translation", [0.0, 0.0, 0.0]), dtype=float)
    if translation.shape != (3,):
        raise ValueError("translation 必须含三个数。")
    convention = str(config.get("convention", "active")).lower()
    if convention == "active":
        transformed = (matrix @ points_array.T).T + translation
        reconstructed = (matrix.T @ (transformed - translation).T).T
        homogeneous = np.eye(4)
        homogeneous[:3, :3] = matrix
        homogeneous[:3, 3] = translation
    elif convention == "passive":
        transformed = (matrix.T @ (points_array - translation).T).T
        reconstructed = (matrix @ transformed.T).T + translation
        homogeneous = np.eye(4)
        homogeneous[:3, :3] = matrix.T
        homogeneous[:3, 3] = -matrix.T @ translation
    else:
        raise ValueError("convention 仅支持 active 或 passive。")
    reconstruction_error = float(np.max(np.linalg.norm(reconstructed - points_array, axis=1)))

    frame["original_x"] = points_array[:, 0]
    frame["original_y"] = points_array[:, 1]
    frame["original_z"] = points_array[:, 2]
    frame["transformed_x"] = transformed[:, 0]
    frame["transformed_y"] = transformed[:, 1]
    frame["transformed_z"] = transformed[:, 2]
    frame["source_frame"] = str(config.get("source_frame", "source"))
    frame["target_frame"] = str(config.get("target_frame", "target"))
    frame["unit"] = str(config.get("unit", ""))

    overwrite = bool(config.get("overwrite", False))
    output_dir = output_directory(config, config_path)
    data_path = output_dir / str(config.get("output", "transformed_coordinates.csv"))
    summary_path = output_dir / str(config.get("summary", "transform_summary.json"))
    ensure_writable(data_path, overwrite=overwrite)
    frame.to_csv(data_path, index=False, encoding="utf-8-sig")

    plot = config.get("plot", {})
    plt = configure_plotting()
    fig = plt.figure(figsize=tuple(plot.get("figsize", [7.2, 6.0])))
    ax = fig.add_subplot(111, projection="3d")
    ax.scatter(*points_array.T, s=22, alpha=0.7, label=str(config.get("source_frame", "source")))
    ax.scatter(*transformed.T, s=22, alpha=0.7, label=str(config.get("target_frame", "target")))
    if bool(plot.get("connect", False)) and len(points_array) <= int(plot.get("max_connections", 1000)):
        for source, target in zip(points_array, transformed):
            ax.plot(*np.vstack([source, target]).T, color="gray", linewidth=0.5, alpha=0.35)
    all_points = np.vstack([points_array, transformed])
    aspect = np.ptp(all_points, axis=0)
    aspect[aspect == 0] = 1.0
    ax.set_box_aspect(aspect)
    unit_suffix = f" / {config['unit']}" if config.get("unit") else ""
    ax.set_xlabel("x" + unit_suffix)
    ax.set_ylabel("y" + unit_suffix)
    ax.set_zlabel("z" + unit_suffix)
    ax.set_title(str(plot.get("title", "三维坐标变换")))
    ax.legend()
    figure_path = output_dir / str(plot.get("output", "transformed_coordinates.png"))
    save_figure(fig, figure_path, overwrite=overwrite, dpi=int(plot.get("dpi", 300)))
    plt.close(fig)

    summary = {
        "input": str(input_path),
        "encoding": encoding,
        "points": int(len(frame)),
        "dropped_invalid_rows": dropped,
        "convention": convention,
        "quaternion_order": "[x, y, z, w]",
        "rotation_matrix": matrix,
        "translation": translation,
        "homogeneous_matrix": homogeneous,
        "determinant": float(np.linalg.det(matrix)),
        "orthogonality_error": float(np.linalg.norm(matrix.T @ matrix - np.eye(3), ord=np.inf)),
        "maximum_reconstruction_error": reconstruction_error,
        "data": str(data_path),
        "figure": str(figure_path),
    }
    write_json(summary_path, summary, overwrite=overwrite)
    summary["summary"] = str(summary_path)
    return summary


if __name__ == "__main__":
    run_cli(
        description="变换三维点云并验证旋转矩阵与逆变换。",
        example_config=EXAMPLE_CONFIG,
        runner=run,
    )
