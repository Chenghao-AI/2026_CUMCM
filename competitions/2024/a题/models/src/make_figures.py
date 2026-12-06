"""Generate publication figures from registered experiment artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from bench_dragon import EntrySpiralPath, TurnPath, board_rectangles, solve_chain


def setup() -> None:
    plt.rcParams.update({
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "figure.dpi": 140,
        "savefig.dpi": 300,
        "axes.grid": True,
        "grid.alpha": 0.22,
    })


def save(fig: plt.Figure, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def q1_figure(project: Path, out: Path) -> None:
    data = np.load(project / "data/processed/q1-results.npz")
    fig, axes = plt.subplots(2, 2, figsize=(9, 8))
    for ax, t in zip(axes.flat, (0, 100, 200, 300)):
        j = int(t)
        xy = data["xy"][j]
        ax.plot(xy[:, 0], xy[:, 1], "-", lw=0.7, color="#2563eb")
        ax.scatter(xy[0, 0], xy[0, 1], s=22, color="#dc2626", zorder=3, label="龙头")
        ax.set_title(f"t = {t} s")
        ax.set_aspect("equal")
        ax.set_xlabel("x / m")
        ax.set_ylabel("y / m")
    save(fig, out / "q1-configurations.png")


def q2_figure(project: Path, out: Path) -> None:
    q2 = json.loads((project / "experiments/q2-summary.json").read_text(encoding="utf-8"))
    sol = solve_chain(EntrySpiralPath(0.55), float(q2["q"]))
    centers, u, v = board_rectangles(sol["xy"])
    fig, ax = plt.subplots(figsize=(7, 6))
    for i in range(28):
        half = (2.86 if i == 0 else 1.65) / 2 + 0.275
        corners = np.array([
            centers[i] + half * u[i] + 0.15 * v[i],
            centers[i] + half * u[i] - 0.15 * v[i],
            centers[i] - half * u[i] - 0.15 * v[i],
            centers[i] - half * u[i] + 0.15 * v[i],
            centers[i] + half * u[i] + 0.15 * v[i],
        ])
        color = "#dc2626" if i in tuple(q2["pair"]) else "#2563eb"
        ax.plot(corners[:, 0], corners[:, 1], color=color, lw=1.0 if color == "#2563eb" else 2.0)
    ax.set_aspect("equal")
    ax.set_title(f"首次接触构型  t = {q2['q']:.6f} s")
    ax.set_xlabel("x / m")
    ax.set_ylabel("y / m")
    save(fig, out / "q2-first-contact.png")


def q3_figure(project: Path, out: Path) -> None:
    q3 = json.loads((project / "experiments/q3-summary.json").read_text(encoding="utf-8"))
    p = np.array(q3["grid_pitch"])
    g = np.array(q3["grid_gap"])
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(p, g, "o-", color="#2563eb", ms=4)
    ax.axhline(0, color="black", lw=0.8)
    ax.axvline(float(q3["pitch_m"]), color="#dc2626", ls="--", label=f"p*={q3['pitch_m']:.6f} m")
    ax.set_xlabel("螺距 p / m")
    ax.set_ylabel("盘入全程最小矩形间隙 / m")
    ax.legend()
    save(fig, out / "q3-pitch-feasibility.png")


def sample_turn(path: TurnPath) -> np.ndarray:
    q = np.linspace(-25.0, path.L + 25.0, 1600)
    return np.stack([path.pos(float(x)) for x in q])


def q4_figure(project: Path, out: Path) -> None:
    q4 = json.loads((project / "experiments/q4-summary.json").read_text(encoding="utf-8"))
    baseline = TurnPath()
    fixed = TurnPath(ratio=2.0, theta_in=q4["optimized_theta"][0], theta_out=q4["optimized_theta"][1])
    rr = q4["relaxed_ratio_candidate"]
    relaxed = TurnPath(ratio=rr["ratio"], theta_in=rr["theta"][0], theta_out=rr["theta"][1])
    fig, ax = plt.subplots(figsize=(7, 7))
    for path, label, color in ((baseline, "边界切点基线", "#64748b"), (fixed, "2:1 严格可行缩短", "#2563eb"), (relaxed, "1:1 扩展对照", "#f59e0b")):
        xy = sample_turn(path)
        ax.plot(xy[:, 0], xy[:, 1], lw=1.5, label=f"{label} (L={path.L:.3f} m)", color=color)
    ang = np.linspace(0, 2 * np.pi, 500)
    ax.plot(4.5 * np.cos(ang), 4.5 * np.sin(ang), "k--", lw=0.8, label="调头空间")
    ax.set_xlim(-6, 6)
    ax.set_ylim(-6, 6)
    ax.set_aspect("equal")
    ax.set_xlabel("x / m")
    ax.set_ylabel("y / m")
    ax.legend(fontsize=8)
    save(fig, out / "q4-turn-paths.png")


def q5_figure(project: Path, out: Path) -> None:
    env = np.load(project / "data/processed/q5-envelope.npz")
    q5 = json.loads((project / "experiments/q5-summary.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(env["q_head"], env["max_speed"], color="#2563eb", lw=1.0)
    ax.scatter([q5["peak_head_q_m"]], [q5["unit_speed_amplification"]], color="#dc2626", zorder=3)
    ax.annotate(f"Amax={q5['unit_speed_amplification']:.6f}", (q5["peak_head_q_m"], q5["unit_speed_amplification"]), xytext=(12, 8), textcoords="offset points")
    ax.set_xlabel("龙头前把手路径坐标 q / m")
    ax.set_ylabel("单位龙头速度下的最大把手速率")
    save(fig, out / "q5-speed-envelope.png")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    out = project / "paper/figures"
    out.mkdir(parents=True, exist_ok=True)
    setup()
    q1_figure(project, out)
    q2_figure(project, out)
    q3_figure(project, out)
    q4_figure(project, out)
    q5_figure(project, out)
    print("generated", len(list(out.glob("*.png"))), "figures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
