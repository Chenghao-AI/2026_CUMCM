#!/usr/bin/env python3
"""Run a registered modeling command with memory guards and concise evidence logs."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from compute_resources import activated_python_env, memory_snapshot, nvidia_snapshot


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--timeout-minutes", type=float, default=0)
    parser.add_argument("--poll-seconds", type=float, default=2.0)
    argv = sys.argv[1:]
    if "--" not in argv:
        raise SystemExit("missing -- command separator")
    separator = argv.index("--")
    args = parser.parse_args(argv[:separator])
    command = argv[separator + 1:]
    if not command:
        raise SystemExit("missing command after --")
    project = args.project.resolve()
    plan_path = project / "experiments" / "compute-plan.json"
    if not plan_path.is_file():
        raise SystemExit("experiments/compute-plan.json is missing")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("status") not in {"approved", "completed"} or plan.get("selected_backend") not in {"cpu", "gpu"}:
        raise SystemExit("compute plan is not approved; run select_compute_backend.py first")
    before = memory_snapshot()
    reserve = float(plan.get("memory_reserve_gb") or 2.5)
    if before["available_gb"] < reserve:
        raise SystemExit(f"preflight blocked: only {before['available_gb']:.2f} GB RAM available; requires at least {reserve:.2f} GB")

    log_dir = project / "logs" / "compute"
    result_dir = project / "experiments" / "results"
    log_dir.mkdir(parents=True, exist_ok=True)
    result_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = log_dir / f"{args.run_id}.stdout.log"
    stderr_path = log_dir / f"{args.run_id}.stderr.log"
    summary_path = result_dir / f"{args.run_id}-run-summary.json"

    compute_python = Path(str(plan.get("compute_python") or command[0]))
    if command[0].lower() in {"python", "python.exe"} and compute_python.is_file():
        command[0] = str(compute_python)
    env = activated_python_env(compute_python, os.environ.copy())
    threads = str(max(1, int(plan.get("threads_per_worker") or 1)))
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        env[name] = threads
    env["MMW_CPU_WORKERS"] = str(max(1, int(plan.get("cpu_workers") or 1)))
    env["MMW_DEVICE"] = "cuda" if plan.get("selected_backend") == "gpu" else "cpu"
    if plan.get("batch_size"):
        env["MMW_BATCH_SIZE"] = str(plan["batch_size"])

    started_at = utc_now()
    started = time.monotonic()
    samples: list[dict] = []
    low_memory_count = 0
    timed_out = False
    memory_guard_triggered = False
    with stdout_path.open("w", encoding="utf-8") as out, stderr_path.open("w", encoding="utf-8") as err:
        process = subprocess.Popen(command, cwd=project, env=env, stdout=out, stderr=err, text=True)
        while process.poll() is None:
            elapsed = time.monotonic() - started
            memory = memory_snapshot()
            gpu = nvidia_snapshot()
            samples.append({"elapsed_seconds": round(elapsed, 2), "memory": memory, "nvidia": gpu})
            if memory["available_gb"] < float(plan.get("memory_hard_floor_gb") or 1.0):
                low_memory_count += 1
            else:
                low_memory_count = 0
            if low_memory_count >= 3:
                memory_guard_triggered = True
                process.terminate()
                break
            if args.timeout_minutes and elapsed > args.timeout_minutes * 60:
                timed_out = True
                process.terminate()
                break
            time.sleep(max(0.5, args.poll_seconds))
        try:
            return_code = process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            return_code = process.wait()

    finished_at = utc_now()
    duration = round(time.monotonic() - started, 3)
    summary = {
        "schema_version": 1,
        "run_id": args.run_id,
        "command": command,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": duration,
        "return_code": return_code,
        "status": "completed" if return_code == 0 and not timed_out and not memory_guard_triggered else "failed",
        "backend": plan.get("selected_backend"),
        "compute_python": plan.get("compute_python"),
        "cpu_workers": plan.get("cpu_workers"),
        "threads_per_worker": plan.get("threads_per_worker"),
        "preflight_memory": before,
        "minimum_available_memory_gb": min((sample["memory"]["available_gb"] for sample in samples), default=before["available_gb"]),
        "peak_gpu_utilization_percent": max((int((sample.get("nvidia") or {}).get("utilization_percent") or 0) for sample in samples), default=0),
        "minimum_gpu_free_mb": min((int((sample.get("nvidia") or {}).get("memory_free_mb") or 10**9) for sample in samples if sample.get("nvidia")), default=None),
        "timed_out": timed_out,
        "memory_guard_triggered": memory_guard_triggered,
        "stdout_path": stdout_path.relative_to(project).as_posix(),
        "stderr_path": stderr_path.relative_to(project).as_posix(),
        "sample_count": len(samples),
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
