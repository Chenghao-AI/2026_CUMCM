#!/usr/bin/env python3
"""Audit adaptive-compute planning and final high-fidelity recomputation evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def load(path: Path, errors: list[str]) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"invalid {path.name}: {exc}")
        return {}


def audit_project(project: Path, release: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    req_path = project / "analysis" / "compute-requirements.json"
    profile_path = project / "state" / "compute-profile.json"
    plan_path = project / "experiments" / "compute-plan.json"
    for path in (req_path, profile_path, plan_path):
        if not path.is_file():
            (errors if release else warnings).append(f"missing compute evidence: {path.relative_to(project).as_posix()}")
    if errors or not all(path.is_file() for path in (req_path, profile_path, plan_path)):
        return {"errors": errors, "warnings": warnings}
    req, profile, plan = load(req_path, errors), load(profile_path, errors), load(plan_path, errors)
    heavy = str(plan.get("workload_class", "")).lower() in {"heavy", "extreme"}
    if req.get("status") not in {"complete", "completed", "approved"}:
        (errors if release else warnings).append("compute requirements are not completed")
    if plan.get("status") not in {"planned", "approved", "completed"}:
        (errors if heavy or release else warnings).append("compute plan is blocked or unfinished")
    if not profile.get("captured_at") or not profile.get("cpu") or not profile.get("memory"):
        errors.append("compute profile lacks timestamp, CPU, or memory evidence")
    backend = plan.get("selected_backend")
    if backend in {"unselected", "benchmark_pending", None, ""}:
        (errors if heavy or release else warnings).append("compute backend selection is unfinished")
    if plan.get("representative_benchmark_required"):
        relative = str(plan.get("representative_benchmark_path") or "")
        if not relative or not (project / relative).is_file():
            errors.append("GPU-capable heavy workload lacks representative benchmark evidence")
        else:
            benchmark = load(project / relative, errors)
            expected_hash = str(plan.get("representative_benchmark_sha256") or "")
            current_hash = hashlib.sha256((project / relative).read_bytes()).hexdigest()
            if not expected_hash or expected_hash != current_hash:
                errors.append("representative benchmark hash is missing or stale")
            acceptance = plan.get("backend_acceptance") or {}
            if float(benchmark.get("relative_error", 1.0)) > float(acceptance.get("max_relative_error", 1e-8)):
                errors.append("GPU benchmark exceeds numerical agreement tolerance")
            if backend == "gpu" and float(benchmark.get("gpu_speedup", 0.0)) < float(acceptance.get("minimum_gpu_speedup", 1.25)):
                errors.append("GPU selected without the required representative speedup")
    if heavy and str(req.get("final_fidelity", "")).lower() not in {"high", "full", "production"}:
        errors.append("heavy workload does not require a high-fidelity final evaluator")
    if (heavy or release) and not str(plan.get("final_recompute_experiment_id") or "").strip():
        errors.append("final high-fidelity recomputation experiment is not registered")
    return {"errors": errors, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    result = audit_project(args.project.resolve(), release=args.release)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
