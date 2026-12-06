"""High-fidelity Robin-boundary sensitivity for Q3 and Q4.

This experiment deliberately excludes the alternative water-activity model and
uses the accepted no-latent temperature boundary.  Q3 keeps the radius fixed;
Q4 uses the measured shrinking radius.  Every bar is a fresh first-passage BDF
solve, with checkpointed tabular output so an interrupted batch can resume.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix

from drying_solver import load_inputs, properties, radial_divergence


VARIATIONS = tuple(range(-50, 51, 10))
PARAMETERS = ("heat_transfer", "mass_transfer")
PARAMETER_CN = {
    "heat_transfer": "对流换热系数",
    "mass_transfer": "对流传质系数",
}
BASE_VALUES = {"heat_transfer": 25.0, "mass_transfer": 8.0e-7}


def configure_plotting() -> None:
    matplotlib.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    matplotlib.rcParams["axes.unicode_minus"] = False


def build_sparsity(nodes: int):
    sparsity = lil_matrix((2 * nodes, 2 * nodes), dtype=int)
    for field_row in (0, 1):
        for i in range(nodes):
            for j in range(max(0, i - 1), min(nodes, i + 2)):
                sparsity[field_row * nodes + i, j] = 1
                sparsity[field_row * nodes + i, nodes + j] = 1
    return sparsity.tocsr()


def solve_sensitivity_case(
    project: Path,
    problem: int,
    heat_multiplier: float,
    mass_multiplier: float,
    nodes: int,
    rtol: float,
    max_step_s: float,
    end_time_s: float,
    sparsity,
) -> dict:
    environment, radius_fn, _ = load_inputs(project)
    moving = problem == 4
    h_t = BASE_VALUES["heat_transfer"] * heat_multiplier
    h_m = BASE_VALUES["mass_transfer"] * mass_multiplier
    n = nodes
    y0 = np.concatenate([np.full(n, 28.0 + 273.15), np.full(n, 2.55)])

    def radius_at(t: float) -> float:
        if not moving:
            return 0.02
        clipped_t = min(max(t, float(radius_fn.x[0])), float(radius_fn.x[-1]))
        return float(radius_fn(clipped_t))

    def rhs(t: float, y: np.ndarray) -> np.ndarray:
        temp = y[:n]
        moisture = y[n:]
        rho, cp, k, diffusivity = properties(problem, moisture, temp)
        t_inf, c_inf = environment.values(t)
        moisture_surface_flux = -h_m * (moisture[-1] - c_inf)
        dcdt = radial_divergence(
            moisture, diffusivity, radius_at(t), moisture_surface_flux
        )
        # Accepted primary heat boundary: convection without latent heat.
        incoming_heat = h_t * (t_inf - temp[-1])
        dtdt = radial_divergence(temp, k, radius_at(t), incoming_heat) / (rho * cp)
        return np.concatenate([dtdt, dcdt])

    def dry_event(_t: float, y: np.ndarray) -> float:
        return float(np.max(y[n:]) - 0.15)

    dry_event.terminal = True
    dry_event.direction = -1.0
    started = time.perf_counter()
    result = solve_ivp(
        rhs,
        (0.0, end_time_s),
        y0,
        method="BDF",
        rtol=rtol,
        atol=np.concatenate([np.full(n, 1.0e-8), np.full(n, 1.0e-10)]),
        events=dry_event,
        max_step=max_step_s,
        jac_sparsity=sparsity,
    )
    elapsed = time.perf_counter() - started
    if not result.success:
        raise RuntimeError(result.message)
    finish = float(result.t_events[0][0]) if len(result.t_events[0]) else None
    if finish is None:
        raise RuntimeError(
            f"Q{problem} did not reach max(C)<0.15 before {end_time_s / 3600:.1f} h"
        )
    final_moisture = result.y[n:, -1]
    return {
        "finish_time_h": finish / 3600.0,
        "nfev": int(result.nfev),
        "njev": int(result.njev),
        "nlu": int(result.nlu),
        "wall_time_s": elapsed,
        "final_max_moisture": float(np.max(final_moisture)),
        "solver_status": "completed",
    }


def write_rows(path: Path, rows: list[dict]) -> None:
    fields = [
        "problem",
        "radius_mode",
        "parameter",
        "parameter_cn",
        "variation_percent",
        "multiplier",
        "coefficient_value",
        "coefficient_unit",
        "finish_time_h",
        "nfev",
        "njev",
        "nlu",
        "wall_time_s",
        "final_max_moisture",
        "solver_status",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda x: (x["problem"], x["parameter"], x["variation_percent"])))


def load_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in (
            "variation_percent",
            "problem",
            "nfev",
            "njev",
            "nlu",
        ):
            row[field] = int(row[field])
        for field in (
            "multiplier",
            "coefficient_value",
            "finish_time_h",
            "wall_time_s",
            "final_max_moisture",
        ):
            row[field] = float(row[field])
    return rows


def plot_case(output_dir: Path, problem: int, parameter: str, rows: list[dict], nodes: int) -> Path:
    subset = sorted(
        (r for r in rows if r["problem"] == problem and r["parameter"] == parameter),
        key=lambda r: r["variation_percent"],
    )
    if len(subset) != len(VARIATIONS):
        raise RuntimeError(f"Q{problem} {parameter} has only {len(subset)} completed levels")
    x = np.arange(len(subset))
    values = np.asarray([r["finish_time_h"] for r in subset])
    baseline = float(next(r["finish_time_h"] for r in subset if r["variation_percent"] == 0))
    changes = values - baseline
    labels = [f"{r['variation_percent']:+d}%" if r["variation_percent"] else "0%" for r in subset]
    colors = ["#dc2626" if change > 0 else "#2563eb" if change < 0 else "#6b7280" for change in changes]
    radius_mode = "固定半径（不考虑收缩）" if problem == 3 else "移动半径（考虑收缩）"

    fig, ax = plt.subplots(figsize=(11.2, 6.3))
    fig.subplots_adjust(left=0.09, right=0.985, bottom=0.20, top=0.88)
    bars = ax.bar(x, changes, width=0.72, color=colors, edgecolor="#374151", linewidth=0.6)
    limit = max(float(np.max(np.abs(changes))) * 1.22, 1.0e-3)
    offset = limit * 0.025
    for bar, change in zip(bars, changes):
        if abs(change) < 1.0e-12:
            continue
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            change + (offset if change > 0 else -offset),
            f"{change:+.3f} h",
            ha="center",
            va="bottom" if change > 0 else "top",
            fontsize=9,
            rotation=0,
        )
    baseline_index = next(i for i, r in enumerate(subset) if r["variation_percent"] == 0)
    ax.scatter([baseline_index], [0.0], marker="D", s=45, color="#6b7280", zorder=4)
    ax.text(
        baseline_index,
        offset,
        "0.000 h",
        ha="center",
        va="bottom",
        fontsize=9,
        color="#374151",
    )
    ax.set_xticks(x, labels)
    ax.set_xlabel(f"{PARAMETER_CN[parameter]}相对基准值的变化程度", labelpad=10)
    ax.set_ylabel(r"相对基准烘干时间变化  $\Delta t=t-t_0$ / h")
    ax.set_title(f"Robin边界下第{problem}问：{PARAMETER_CN[parameter]}敏感性")
    ax.axhline(0.0, color="#111827", linewidth=1.1, zorder=3)
    ax.grid(axis="y", linestyle="--", alpha=0.28)
    ax.set_axisbelow(True)
    ax.margins(x=0.018)
    ax.set_ylim(-limit, limit)
    ax.text(
        0.985,
        0.955,
        rf"基准工况：$t_0={baseline:.3f}\,\mathrm{{h}}$",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=10,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "white", "edgecolor": "#9ca3af", "alpha": 0.92},
    )
    fig.text(
        0.5,
        0.035,
        f"{radius_mode}；无潜热对流温度边界；红色表示烘干时间增加，蓝色表示烘干时间减少",
        ha="center",
        fontsize=9,
        color="#374151",
    )
    filename = f"Q{problem}_{PARAMETER_CN[parameter]}敏感性.png"
    output = output_dir / filename
    fig.savefig(output, dpi=320, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output


def main() -> None:
    _pkg_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path, nargs="?", default=_pkg_root,
                        help="代码包根目录（其下需有 data/processed/raw-inputs.json），默认 release/code")
    parser.add_argument("--output-dir", type=Path, default=_pkg_root / "results" / "surface_coefficient_sensitivity")
    parser.add_argument("--nodes", type=int, default=1601)
    parser.add_argument("--rtol", type=float, default=2.0e-8)
    parser.add_argument("--max-step-s", type=float, default=60.0)
    parser.add_argument("--end-time-h", type=float, default=480.0)
    parser.add_argument("--restart", action="store_true", help="Ignore compatible checkpoints")
    args = parser.parse_args()

    project = args.project.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    configure_plotting()

    config = {
        "experiment": "Robin coefficient sensitivity for Q3/Q4",
        "moisture_boundary": "Robin without water activity",
        "temperature_boundary": "convective without latent heat",
        "radius_mode": {"3": "fixed", "4": "measured shrinking radius"},
        "variations_percent": list(VARIATIONS),
        "base_heat_transfer_w_m2_k": BASE_VALUES["heat_transfer"],
        "base_mass_transfer_m_s": BASE_VALUES["mass_transfer"],
        "nodes": args.nodes,
        "rtol": args.rtol,
        "atol_temperature": 1.0e-8,
        "atol_moisture": 1.0e-10,
        "max_step_s": args.max_step_s,
        "end_time_h": args.end_time_h,
        "backend": "CPU sparse BDF",
        "cpu_workers": int(os.environ.get("MMW_CPU_WORKERS", "1")),
    }
    config_blob = json.dumps(config, ensure_ascii=False, sort_keys=True).encode("utf-8")
    config["config_sha256"] = hashlib.sha256(config_blob).hexdigest()
    config_path = output_dir / "计算配置.json"
    csv_path = output_dir / "敏感性分析结果.csv"

    compatible = False
    if config_path.exists() and not args.restart:
        old_config = json.loads(config_path.read_text(encoding="utf-8"))
        compatible = old_config.get("config_sha256") == config["config_sha256"]
    rows = load_rows(csv_path) if compatible and not args.restart else []
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    completed = {(r["problem"], r["parameter"], r["variation_percent"]) for r in rows}
    sparsity = build_sparsity(args.nodes)

    for problem in (3, 4):
        for parameter in PARAMETERS:
            for variation in VARIATIONS:
                key = (problem, parameter, variation)
                if key in completed:
                    print(f"checkpoint Q{problem} {parameter} {variation:+d}%", flush=True)
                    continue
                multiplier = 1.0 + variation / 100.0
                heat_multiplier = multiplier if parameter == "heat_transfer" else 1.0
                mass_multiplier = multiplier if parameter == "mass_transfer" else 1.0
                print(f"solving Q{problem} {parameter} {variation:+d}%", flush=True)
                metrics = solve_sensitivity_case(
                    project=project,
                    problem=problem,
                    heat_multiplier=heat_multiplier,
                    mass_multiplier=mass_multiplier,
                    nodes=args.nodes,
                    rtol=args.rtol,
                    max_step_s=args.max_step_s,
                    end_time_s=args.end_time_h * 3600.0,
                    sparsity=sparsity,
                )
                coefficient = BASE_VALUES[parameter] * multiplier
                rows.append(
                    {
                        "problem": problem,
                        "radius_mode": "fixed" if problem == 3 else "shrinking",
                        "parameter": parameter,
                        "parameter_cn": PARAMETER_CN[parameter],
                        "variation_percent": variation,
                        "multiplier": multiplier,
                        "coefficient_value": coefficient,
                        "coefficient_unit": "W/(m^2*K)" if parameter == "heat_transfer" else "m/s",
                        **metrics,
                    }
                )
                write_rows(csv_path, rows)
                completed.add(key)
                print(
                    f"completed Q{problem} {parameter} {variation:+d}%: "
                    f"{metrics['finish_time_h']:.9f} h, {metrics['wall_time_s']:.1f} s",
                    flush=True,
                )

    # Refresh the canonical table after a checkpoint-only rerun so every
    # registered output is newer than the executable that produced it.
    write_rows(csv_path, rows)
    figures = [
        plot_case(output_dir, problem, parameter, rows, args.nodes)
        for problem in (3, 4)
        for parameter in PARAMETERS
    ]
    summary = {
        "status": "completed",
        "config_sha256": config["config_sha256"],
        "row_count": len(rows),
        "figures": [str(path) for path in figures],
        "results_csv": str(csv_path),
        "max_event_residual": max(abs(r["final_max_moisture"] - 0.15) for r in rows),
        "total_solver_wall_time_s": sum(r["wall_time_s"] for r in rows),
    }
    (output_dir / "运行摘要.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
