"""Generate publication figures only from registered project experiments."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from smoke_geometry import (
    BombPlan, MISSILES, UAVS, cloud_position, missile_position,
    collective_plans_measure, plans_measure, screening_margin,
    target_boundary_points,
)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "axes.unicode_minus": False,
    "figure.dpi": 140, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.22,
})

KEYS = ("uav", "missile", "heading_deg", "speed", "release_time", "delay")
COLORS = {"M1": "#1f77b4", "M2": "#d95f02", "M3": "#1b9e77"}


def load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def as_plan(row: dict) -> BombPlan:
    return BombPlan(**{key: row[key] for key in KEYS})


def save(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    exp = args.project / "experiments"
    out = args.project / "paper" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    final = json.loads((exp / "results" / "EXP202-final-solutions.json").read_text(encoding="utf-8"))

    # 1. Three-dimensional geometry of the fixed Q1 trajectory.
    q1 = as_plan(final["Q1"]["M1"]["plans"][0])
    times = np.linspace(0, 12, 180)
    missile = missile_position("M1", times)
    cloud_t = np.linspace(q1.detonation_time, min(q1.detonation_time + 12, 16), 100)
    cloud = cloud_position(q1, cloud_t)
    target = target_boundary_points(72, 3)
    fig = plt.figure(figsize=(8.5, 5.6)); ax = fig.add_subplot(111, projection="3d")
    ax.plot(missile[:, 0], missile[:, 1], missile[:, 2], color=COLORS["M1"], lw=2, label="M1")
    ax.plot(cloud[:, 0], cloud[:, 1], cloud[:, 2], color="#7b3294", lw=2, label="cloud center")
    ax.scatter(target[:, 0], target[:, 1], target[:, 2], s=3, color="#d73027", alpha=.45, label="target cylinder")
    rp = np.asarray(final["Q1"]["M1"]["plans"][0]["release_position"])
    dp = np.asarray(final["Q1"]["M1"]["plans"][0]["detonation_position"])
    ax.scatter(*rp, marker="s", s=45, color="#fdae61", label="release")
    ax.scatter(*dp, marker="*", s=90, color="#542788", label="detonation")
    ax.set(xlabel="x / m", ylabel="y / m", zlabel="z / m")
    ax.view_init(elev=18, azim=-72); ax.legend(frameon=False, fontsize=8, ncol=2)
    save(fig, out / "geometry-3d.png")

    # 2. Q1 worst-line-of-sight margin and event roots.
    t = np.linspace(q1.detonation_time, q1.detonation_time + 12, 500)
    margin = screening_margin(q1, t, "full", 360, 11)
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    ax.plot(t, margin, color="#1f77b4", lw=1.8)
    ax.axhline(0, color="black", lw=1)
    for k, root in enumerate(final["Q1"]["M1"]["intervals"][0]):
        ax.axvline(root, color="#d95f02", ls="--", lw=1.2, label="event root" if k == 0 else None)
    ax.fill_between(t, margin, 0, where=margin <= 0, color="#66c2a5", alpha=.35, label="full cover")
    ax.set(xlabel="mission time / s", ylabel="worst geometric margin / m", ylim=(-2.0, 18))
    ax.legend(frameon=False)
    save(fig, out / "q1-margin.png")

    # 3. Q2 local objective profile in heading and speed.
    q2 = as_plan(final["Q2"]["M1"]["plans"][0])
    headings = np.linspace(q2.heading_deg - 1.8, q2.heading_deg + 1.8, 25)
    speeds = np.linspace(132, 140, 25)
    response = np.empty((len(speeds), len(headings)))
    for iy, speed in enumerate(speeds):
        for ix, heading in enumerate(headings):
            p = BombPlan("FY1", "M1", float(heading), float(speed), q2.release_time, q2.delay)
            response[iy, ix] = plans_measure([p], "full", dt=.06, n_angle=72, n_z=5)[0]
    fig, ax = plt.subplots(figsize=(7.7, 4.8))
    mesh = ax.contourf(headings, speeds, response, levels=18, cmap="viridis")
    ax.scatter([q2.heading_deg], [q2.speed], marker="*", s=100, color="white", edgecolor="black")
    fig.colorbar(mesh, ax=ax, label="full-cover duration / s")
    ax.set(xlabel="heading / degree", ylabel="speed / (m/s)")
    save(fig, out / "q2-profile.png")

    # 4. Q2 multistart distribution.
    multi = load_csv(exp / "validation-q2-multistart.csv")
    values = np.array([float(row["duration_seconds"]) for row in multi])
    fig, ax = plt.subplots(figsize=(7.8, 4.0))
    ax.scatter(np.arange(1, len(values)+1), values, s=44, color="#1f77b4")
    ax.axhline(values.mean(), color="#d95f02", ls="--", label=f"mean = {values.mean():.6f} s")
    ax.set(xlabel="local start index", ylabel="full-cover duration / s", xticks=np.arange(1, len(values)+1))
    ax.ticklabel_format(axis="y", style="plain", useOffset=False)
    ax.set_ylim(values.min()-8e-6, values.max()+8e-6)
    ax.legend(frameon=False)
    save(fig, out / "q2-multistart.png")

    # 5. Q3 individual intervals and union.
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    for row, p in enumerate(final["Q3"]["M1"]["plans"], 1):
        for a, b in p["intervals"]:
            ax.broken_barh([(a, b-a)], (row-.32, .64), facecolors="#4c78a8")
    for a, b in final["Q3"]["M1"]["intervals"]:
        ax.broken_barh([(a, b-a)], (4-.32, .64), facecolors="#f58518")
    ax.set(xlabel="mission time / s", yticks=[1,2,3,4], yticklabels=["bomb 1","bomb 2","bomb 3","union"])
    save(fig, out / "q3-interval-union.png")

    # 6. Q4 separated UAV windows.
    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    for row, p in enumerate(final["Q4"]["M1"]["plans"], 1):
        for a, b in p["intervals"]:
            ax.broken_barh([(a, b-a)], (row-.32, .64), facecolors="#4c78a8")
            ax.text((a+b)/2, row, f"{b-a:.3f}", ha="center", va="center", color="white", fontsize=8)
    ax.set(xlabel="mission time / s", yticks=[1,2,3], yticklabels=[p["uav"] for p in final["Q4"]["M1"]["plans"]])
    save(fig, out / "q4-uav-windows.png")

    # 7. All final coverage timelines.
    fig, axes = plt.subplots(5, 1, figsize=(9.2, 8.0))
    for ax, question in zip(axes, ("Q1", "Q2", "Q3", "Q4", "Q5")):
        missiles = ("M1",) if question != "Q5" else ("M1", "M2", "M3")
        for row, missile_name in enumerate(missiles):
            for a, b in final[question][missile_name]["intervals"]:
                ax.broken_barh([(a, b-a)], (row-.31, .62), facecolors=COLORS[missile_name])
        ax.set_yticks(range(len(missiles)), missiles); ax.set_title(question, loc="left", fontweight="bold")
        ax.set_xlabel("mission time / s")
    save(fig, out / "coverage-timelines-final.png")

    # 8. Q5 UAV-missile allocation matrix by positive bombs.
    matrix = np.zeros((5, 3), dtype=int)
    uav_names = [f"FY{i}" for i in range(1, 6)]; missile_names = ["M1", "M2", "M3"]
    for missile_name in missile_names:
        for p in final["Q5"][missile_name]["plans"]:
            matrix[uav_names.index(p["uav"]), missile_names.index(missile_name)] += 1
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    image = ax.imshow(matrix, cmap="Blues", vmin=0, vmax=3)
    for i in range(5):
        for j in range(3): ax.text(j, i, str(matrix[i,j]), ha="center", va="center", fontsize=12)
    ax.set(xticks=range(3), xticklabels=missile_names, yticks=range(5), yticklabels=uav_names,
           xlabel="missile", ylabel="UAV")
    fig.colorbar(image, ax=ax, label="number of effective bombs")
    save(fig, out / "q5-allocation-matrix.png")

    # 9. Q5 internal semantics audit: assignment filter, cross effects, and
    # spatial collaboration are added one layer at a time to the same plan.
    q5_plans = []
    for missile_name in missile_names:
        q5_plans.extend(as_plan(p) for p in final["Q5"][missile_name]["plans"])
    assigned = []
    cross_effect = []
    collaborative = []
    for missile_name in missile_names:
        assigned.append(plans_measure(
            [p for p in q5_plans if p.missile == missile_name], "full",
            dt=.04,n_angle=72,n_z=5,
        )[0])
        clones = [BombPlan(p.uav,missile_name,p.heading_deg,p.speed,p.release_time,p.delay) for p in q5_plans]
        cross_effect.append(plans_measure(clones,"full",dt=.04,n_angle=72,n_z=5)[0])
        collaborative.append(collective_plans_measure(
            q5_plans,missile_name,"full",dt=.04,n_angle=72,n_z=5
        )[0])
    stages = np.array([
        assigned,
        cross_effect,
        collaborative,
    ])
    labels = ["assignment-filtered", "all-cloud cross effects", "spatial collaboration"]
    fig, ax = plt.subplots(figsize=(8.0, 4.5)); bottom = np.zeros(3)
    for j, missile_name in enumerate(missile_names):
        ax.bar(labels, stages[:, j], bottom=bottom, label=missile_name, color=COLORS[missile_name])
        bottom += stages[:, j]
    for i, total in enumerate(bottom): ax.text(i, total+.16, f"{total:.3f}", ha="center", fontsize=9)
    ax.set(ylabel="sum of per-missile durations / s"); ax.legend(frameon=False, ncol=3)
    save(fig, out / "q5-internal-ablation.png")

    # 10. Resolution convergence relative to the densest registered value.
    resolution = load_csv(exp / "validation-resolution.csv")
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    for question in ("Q1", "Q2", "Q3", "Q4"):
        rows = [r for r in resolution if r["question"] == question and r["missile"] == "M1"]
        vals = np.array([float(r["duration_seconds"]) for r in rows])
        ax.plot(["72x5", "180x7", "360x11"], np.abs(vals-vals[-1])*1000, marker="o", label=question)
    ax.set(xlabel="angular x vertical sampling", ylabel="absolute change from densest / ms")
    ax.legend(frameon=False, ncol=4)
    save(fig, out / "resolution-convergence.png")

    # 11. Criterion sensitivity.
    criteria_rows = load_csv(exp / "validation-criteria.csv")
    questions = ["Q1", "Q2", "Q3", "Q4"]
    criteria = ["full", "p95", "p90", "center"]
    x = np.arange(len(questions)); width = .19
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    for i, criterion in enumerate(criteria):
        vals = [float(next(r["duration_seconds"] for r in criteria_rows if r["question"] == q and r["criterion"] == criterion)) for q in questions]
        ax.bar(x+(i-1.5)*width, vals, width, label=criterion)
    ax.set(xticks=x, xticklabels=questions, ylabel="duration / s"); ax.legend(frameon=False, ncol=4)
    save(fig, out / "criterion-sensitivity.png")

    # 12. Q5 physical-parameter sensitivity.
    parameter_rows = load_csv(exp / "validation-parameters.csv")
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 4.0))
    for ax, parameter, xlabel in zip(axes, ("cloud_radius", "sink_speed"), ("cloud radius / m", "sink speed / (m/s)")):
        rows = [r for r in parameter_rows if r["question"] == "Q5" and r["missile"] == "TOTAL" and r["parameter"] == parameter]
        ax.plot([float(r["value"]) for r in rows], [float(r["duration_seconds"]) for r in rows], marker="o", lw=2)
        ax.set(xlabel=xlabel, ylabel="Q5 total duration / s")
    save(fig, out / "q5-parameter-sensitivity.png")

    # 13. Independent fixed-step versus event-root integration.
    cross = load_csv(exp / "validation-cross-method.csv")
    labels = [f"{r['question']}-{r['missile']}" for r in cross]
    errors = [1000*float(r["absolute_difference"]) for r in cross]
    fig, ax = plt.subplots(figsize=(8.4, 4.0))
    ax.bar(labels, errors, color="#4c78a8")
    ax.set(ylabel="absolute difference / ms", xlabel="scenario")
    ax.tick_params(axis="x", rotation=35)
    save(fig, out / "cross-method-errors.png")


if __name__ == "__main__":
    main()
