#!/usr/bin/env python3
"""Smoke-test numerical agreement and throughput for NumPy and optional CuPy."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def timed_kernel(xp, size: int, repeats: int) -> tuple[float, float]:
    x = xp.linspace(-3.0, 3.0, size, dtype=xp.float64)
    result = None
    started = time.perf_counter()
    for _ in range(repeats):
        result = xp.sum(xp.exp(-(x * x)) * xp.cos(7.0 * x))
    if hasattr(xp, "cuda"):
        xp.cuda.Stream.null.synchronize()
    elapsed = time.perf_counter() - started
    return elapsed, float(result.get() if hasattr(result, "get") else result)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--size", type=int, default=4_000_000)
    parser.add_argument("--repeats", type=int, default=8)
    args = parser.parse_args()
    import numpy as np

    cpu_seconds, cpu_value = timed_kernel(np, args.size, args.repeats)
    result = {"schema_version": 1, "kernel": "batched-vector-math", "size": args.size, "repeats": args.repeats, "cpu_seconds": cpu_seconds, "cpu_value": cpu_value, "gpu_available": False, "accepted": False}
    try:
        import cupy as cp

        timed_kernel(cp, min(args.size, 100_000), 1)
        gpu_seconds, gpu_value = timed_kernel(cp, args.size, args.repeats)
        relative_error = abs(gpu_value - cpu_value) / max(1.0, abs(cpu_value))
        speedup = cpu_seconds / gpu_seconds
        result.update({"gpu_available": True, "gpu_seconds": gpu_seconds, "gpu_value": gpu_value, "relative_error": relative_error, "gpu_speedup": speedup, "accepted": relative_error <= 1e-8 and speedup >= 1.25})
    except Exception as exc:
        result["gpu_error"] = str(exc)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("gpu_available") else 2


if __name__ == "__main__":
    raise SystemExit(main())
