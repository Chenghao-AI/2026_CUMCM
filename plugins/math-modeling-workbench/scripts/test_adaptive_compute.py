#!/usr/bin/env python3
"""Deterministic tests for adaptive compute planning and audit behavior."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_ROOT = Path(__file__).resolve().parent


def project_fixture(root: Path, *, gpu: bool, available_gb: float, kernel: str = "monte_carlo") -> Path:
    project = root / "project"
    for relative in ("analysis", "state", "experiments/results"):
        (project / relative).mkdir(parents=True, exist_ok=True)
    requirements = {
        "schema_version": 1, "status": "completed", "workload_class": "heavy",
        "kernel_type": kernel, "parameter_dimension": 20, "estimated_evaluations": 1_000_000,
        "estimated_memory_per_worker_mb": 512, "gpu_allowed": True, "final_fidelity": "high",
    }
    profile = {
        "schema_version": 1, "captured_at": "2026-01-01T00:00:00+00:00",
        "cpu": {"logical": 32, "physical": 16},
        "memory": {"total_gb": 16.0, "available_gb": available_gb},
        "nvidia": {"memory_total_mb": 8151} if gpu else None,
        "selected_compute_python": {"path": sys.executable, "cupy_cuda": gpu, "torch_cuda": False},
    }
    (project / "analysis/compute-requirements.json").write_text(json.dumps(requirements), encoding="utf-8")
    (project / "state/compute-profile.json").write_text(json.dumps(profile), encoding="utf-8")
    return project


class AdaptiveComputeTests(unittest.TestCase):
    def test_gpu_candidate_requires_benchmark(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = project_fixture(Path(temp), gpu=True, available_gb=12.0)
            run = subprocess.run([sys.executable, str(SCRIPT_ROOT / "plan_compute.py"), str(project)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            plan = json.loads((project / "experiments/compute-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["selected_backend"], "benchmark_pending")
            self.assertTrue(plan["representative_benchmark_required"])
            self.assertLessEqual(plan["cpu_workers"], 19)

    def test_memory_pressure_blocks_launch_plan(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = project_fixture(Path(temp), gpu=False, available_gb=1.5)
            run = subprocess.run([sys.executable, str(SCRIPT_ROOT / "plan_compute.py"), str(project)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            plan = json.loads((project / "experiments/compute-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["status"], "blocked")
            self.assertEqual(plan["cpu_workers"], 1)

    def test_branch_heavy_stays_on_cpu(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = project_fixture(Path(temp), gpu=True, available_gb=12.0, kernel="milp")
            run = subprocess.run([sys.executable, str(SCRIPT_ROOT / "plan_compute.py"), str(project)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0)
            plan = json.loads((project / "experiments/compute-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["selected_backend"], "cpu")
            self.assertFalse(plan["representative_benchmark_required"])

    def test_backend_selector_accepts_fast_accurate_gpu(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = project_fixture(Path(temp), gpu=True, available_gb=12.0)
            subprocess.run([sys.executable, str(SCRIPT_ROOT / "plan_compute.py"), str(project)], check=True, capture_output=True, text=True)
            benchmark = {"gpu_available": True, "relative_error": 1e-12, "gpu_speedup": 4.0}
            path = project / "experiments/results/representative-backend-benchmark.json"
            path.write_text(json.dumps(benchmark), encoding="utf-8")
            run = subprocess.run([sys.executable, str(SCRIPT_ROOT / "select_compute_backend.py"), str(project)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            plan = json.loads((project / "experiments/compute-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["selected_backend"], "gpu")
            self.assertEqual(plan["status"], "approved")

    def test_runner_writes_compact_summary(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            for relative in ("experiments/results", "logs"):
                (project / relative).mkdir(parents=True, exist_ok=True)
            plan = {"status": "approved", "selected_backend": "cpu", "compute_python": sys.executable, "cpu_workers": 2, "threads_per_worker": 1, "memory_reserve_gb": 0.1, "memory_hard_floor_gb": 0.05}
            (project / "experiments/compute-plan.json").write_text(json.dumps(plan), encoding="utf-8")
            command = [sys.executable, str(SCRIPT_ROOT / "run_compute_job.py"), str(project), "--run-id", "smoke", "--", sys.executable, "-c", "print('ok')"]
            run = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            summary = json.loads((project / "experiments/results/smoke-run-summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["status"], "completed")
            self.assertEqual(summary["cpu_workers"], 2)


if __name__ == "__main__":
    unittest.main()
