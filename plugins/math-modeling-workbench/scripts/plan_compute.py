#!/usr/bin/env python3
"""Create an adaptive CPU/GPU execution plan from workload and machine evidence."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


GPU_KERNELS = {"monte_carlo", "vectorized_simulation", "dense_linear_algebra", "differentiable_fit", "neural_network", "batched_geometry"}
CPU_BRANCH_KERNELS = {"milp", "branch_and_bound", "graph_search", "event_simulation", "branch_heavy"}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def classify(req: dict) -> str:
    explicit = str(req.get("workload_class", "unknown")).lower()
    if explicit in {"light", "moderate", "heavy", "extreme"}:
        return explicit
    evaluations = int(req.get("estimated_evaluations") or 0)
    dimensions = int(req.get("parameter_dimension") or 0)
    minutes = float(req.get("estimated_runtime_minutes") or 0)
    score = (evaluations >= 100_000) + (evaluations >= 10_000_000) + (dimensions >= 12) + (dimensions >= 50) + (minutes >= 10) + (minutes >= 120)
    return "light" if score <= 1 else "moderate" if score <= 3 else "heavy" if score <= 5 else "extreme"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    req_path = project / "analysis" / "compute-requirements.json"
    profile_path = project / "state" / "compute-profile.json"
    if not req_path.is_file() or not profile_path.is_file():
        raise SystemExit("run resource probe and complete analysis/compute-requirements.json first")
    req, profile = load(req_path), load(profile_path)
    workload = classify(req)
    kernel = str(req.get("kernel_type", "unknown")).lower()
    memory = profile.get("memory", {})
    total_gb = float(memory.get("total_gb") or 0)
    available_gb = float(memory.get("available_gb") or 0)
    reserve_gb = max(2.5, round(total_gb * 0.15, 2))
    hard_floor_gb = max(1.0, round(total_gb * 0.07, 2))
    per_worker_gb = max(0.128, float(req.get("estimated_memory_per_worker_mb") or 512) / 1024)
    logical = int(profile.get("cpu", {}).get("logical") or 1)
    physical = int(profile.get("cpu", {}).get("physical") or max(1, logical // 2))
    cpu_limit = max(1, logical - 2)
    memory_limit = max(1, math.floor(max(0.0, available_gb - reserve_gb) / per_worker_gb))
    branch_heavy = bool(req.get("branch_heavy")) or kernel in CPU_BRANCH_KERNELS
    cpu_workers = min(cpu_limit, memory_limit)
    threads_per_worker = 1
    if kernel in {"dense_linear_algebra", "single_fit", "sparse_linear_algebra"}:
        cpu_workers = 1
        threads_per_worker = min(cpu_limit, max(1, physical))

    selected_python = profile.get("selected_compute_python") or {}
    gpu_runtime = bool(selected_python.get("cupy_cuda") or selected_python.get("torch_cuda"))
    nvidia = profile.get("nvidia") or {}
    gpu_eligible = bool(req.get("gpu_allowed", True)) and kernel in GPU_KERNELS and bool(nvidia.get("memory_total_mb")) and gpu_runtime and not branch_heavy
    benchmark_required = gpu_eligible and workload in {"moderate", "heavy", "extreme"}
    selected_backend = "cpu"
    reason = "branch-heavy or CPU-oriented kernel" if branch_heavy else "GPU runtime unavailable or workload is not GPU-suitable"
    if gpu_eligible:
        selected_backend = "benchmark_pending" if benchmark_required else "gpu"
        reason = "GPU-suitable batched kernel; select GPU only after representative correctness and speed benchmark"

    warnings: list[str] = []
    if available_gb < reserve_gb + per_worker_gb:
        warnings.append("insufficient currently available RAM for an expensive run; close applications or reduce the batch before launch")
    if total_gb and total_gb < 24:
        warnings.append("system RAM below 24 GB; chunk arrays and avoid duplicating datasets across workers")
    if nvidia and int(nvidia.get("memory_total_mb") or 0) < 10_000:
        warnings.append("GPU VRAM below 10 GB; use chunked batches and keep final validation outputs off-device")

    strategies = ["vectorize evaluator", "cache invariant terms", "checkpoint and resume", "coarse-to-fine search", "deterministic seeds"]
    if kernel == "monte_carlo":
        strategies += ["Sobol or Latin-hypercube sampling", "variance reduction", "adaptive sample allocation"]
    if workload in {"heavy", "extreme"}:
        strategies += ["surrogate or multi-fidelity screening", "prune dominated or infeasible candidates", "independent high-fidelity final recomputation"]

    plan = {
        "schema_version": 1,
        "status": "blocked" if warnings and available_gb < reserve_gb + per_worker_gb else "planned",
        "workload_class": workload,
        "kernel_type": kernel,
        "profile_path": "state/compute-profile.json",
        "requirements_path": "analysis/compute-requirements.json",
        "compute_python": selected_python.get("path", ""),
        "selected_backend": selected_backend,
        "backend_reason": reason,
        "cpu_workers": cpu_workers,
        "threads_per_worker": threads_per_worker,
        "memory_reserve_gb": reserve_gb,
        "memory_hard_floor_gb": hard_floor_gb,
        "gpu_memory_reserve_mb": 768,
        "batch_size": None,
        "representative_benchmark_required": benchmark_required,
        "representative_benchmark_path": "experiments/results/representative-backend-benchmark.json" if benchmark_required else "",
        "backend_acceptance": {"max_relative_error": 1e-8, "minimum_gpu_speedup": 1.25},
        "final_recompute_experiment_id": "",
        "algorithmic_acceleration": strategies,
        "warnings": warnings,
    }
    output = project / "experiments" / "compute-plan.json"
    output.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 2 if plan["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
