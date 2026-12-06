#!/usr/bin/env python3
"""Approve GPU or fall back to CPU from representative benchmark evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    plan_path = project / "experiments" / "compute-plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if not plan.get("representative_benchmark_required"):
        if plan.get("selected_backend") in {"unselected", "benchmark_pending", None, ""}:
            plan["selected_backend"] = "cpu"
        plan["status"] = "approved"
        plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    relative = str(plan.get("representative_benchmark_path") or "")
    benchmark_path = project / relative
    if not benchmark_path.is_file():
        raise SystemExit(f"representative benchmark is missing: {relative}")
    benchmark = json.loads(benchmark_path.read_text(encoding="utf-8"))
    acceptance = plan.get("backend_acceptance") or {}
    tolerance = float(acceptance.get("max_relative_error", 1e-8))
    minimum_speedup = float(acceptance.get("minimum_gpu_speedup", 1.25))
    relative_error = float(benchmark.get("relative_error", 1.0))
    speedup = float(benchmark.get("gpu_speedup", 0.0))
    gpu_passes = bool(benchmark.get("gpu_available", True)) and relative_error <= tolerance and speedup >= minimum_speedup
    plan["selected_backend"] = "gpu" if gpu_passes else "cpu"
    plan["status"] = "approved"
    plan["backend_reason"] = (
        f"representative evaluator passed: relative_error={relative_error:.6g}, gpu_speedup={speedup:.6g}"
        if gpu_passes else
        f"CPU fallback: representative GPU evidence failed threshold; relative_error={relative_error:.6g}, gpu_speedup={speedup:.6g}"
    )
    plan["representative_benchmark_sha256"] = hashlib.sha256(benchmark_path.read_bytes()).hexdigest()
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"selected_backend": plan["selected_backend"], "status": plan["status"], "reason": plan["backend_reason"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
