#!/usr/bin/env python3
"""Portable resource probes and policy helpers for compute-intensive modeling."""

from __future__ import annotations

import ctypes
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


GIB = 1024 ** 3


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def memory_snapshot() -> dict[str, float]:
    try:
        import psutil  # type: ignore

        mem = psutil.virtual_memory()
        return {
            "total_gb": round(mem.total / GIB, 3),
            "available_gb": round(mem.available / GIB, 3),
            "percent_used": round(mem.percent, 1),
        }
    except Exception:
        pass
    if os.name == "nt":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.c_ulong),
                ("memory_load", ctypes.c_ulong),
                ("total_physical", ctypes.c_ulonglong),
                ("available_physical", ctypes.c_ulonglong),
                ("total_page_file", ctypes.c_ulonglong),
                ("available_page_file", ctypes.c_ulonglong),
                ("total_virtual", ctypes.c_ulonglong),
                ("available_virtual", ctypes.c_ulonglong),
                ("available_extended_virtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatus()
        status.length = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return {
                "total_gb": round(status.total_physical / GIB, 3),
                "available_gb": round(status.available_physical / GIB, 3),
                "percent_used": float(status.memory_load),
            }
    return {"total_gb": 0.0, "available_gb": 0.0, "percent_used": 0.0}


def physical_cpu_count() -> int:
    try:
        import psutil  # type: ignore

        return int(psutil.cpu_count(logical=False) or 0)
    except Exception:
        pass
    if os.name == "nt":
        command = [
            "powershell", "-NoProfile", "-Command",
            "(Get-CimInstance Win32_Processor | Measure-Object NumberOfCores -Sum).Sum",
        ]
        try:
            return int(subprocess.check_output(command, text=True, timeout=10).strip())
        except Exception:
            pass
    return max(1, (os.cpu_count() or 2) // 2)


def nvidia_snapshot() -> dict[str, Any] | None:
    executable = shutil.which("nvidia-smi")
    if not executable:
        return None
    fields = [
        "name", "driver_version", "memory.total", "memory.free",
        "temperature.gpu", "utilization.gpu", "compute_cap",
    ]
    try:
        line = subprocess.check_output(
            [executable, f"--query-gpu={','.join(fields)}", "--format=csv,noheader,nounits"],
            text=True, timeout=15, errors="replace",
        ).splitlines()[0]
        values = [item.strip() for item in line.split(",")]
        return {
            "name": values[0],
            "driver_version": values[1],
            "memory_total_mb": int(float(values[2])),
            "memory_free_mb": int(float(values[3])),
            "temperature_c": int(float(values[4])),
            "utilization_percent": int(float(values[5])),
            "compute_capability": values[6],
        }
    except Exception as exc:
        return {"probe_error": str(exc)}


def package_flags() -> dict[str, bool]:
    names = ["numpy", "scipy", "pandas", "sklearn", "numba", "cupy", "torch", "jax", "optuna", "pymoo", "joblib", "psutil"]
    return {name: importlib.util.find_spec(name) is not None for name in names}


def candidate_pythons() -> list[Path]:
    values: list[Path] = []
    configured = os.environ.get("MMW_COMPUTE_PYTHON")
    if configured:
        values.append(Path(configured))
    profile = Path.home() / ".codex" / "math-modeling-workbench" / "compute-env.json"
    if profile.is_file():
        try:
            values.append(Path(json.loads(profile.read_text(encoding="utf-8"))["python"]))
        except Exception:
            pass
    values.extend([
        Path.home() / ".conda" / "envs" / "mmw-compute" / "python.exe",
        Path.home() / "miniconda3" / "envs" / "mmw-compute" / "python.exe",
        Path(sys.executable),
    ])
    unique: list[Path] = []
    for value in values:
        resolved = value.expanduser().resolve()
        if resolved.is_file() and resolved not in unique:
            unique.append(resolved)
    return unique


def probe_python(path: Path) -> dict[str, Any]:
    snippet = r'''
import importlib.util, json, sys
names = ["numpy","scipy","pandas","sklearn","numba","cupy","torch","jax","optuna","pymoo","joblib","psutil"]
out = {"version": sys.version.split()[0], "packages": {n: importlib.util.find_spec(n) is not None for n in names}}
out["cupy_cuda"] = False
out["torch_cuda"] = False
if out["packages"]["cupy"]:
    try:
        import cupy as cp
        out["cupy_cuda"] = cp.cuda.runtime.getDeviceCount() > 0
        if out["cupy_cuda"]: out["cupy_device"] = cp.cuda.runtime.getDeviceProperties(0)["name"].decode(errors="replace")
    except Exception as e: out["cupy_error"] = str(e)
if out["packages"]["torch"]:
    try:
        import torch
        out["torch_cuda"] = bool(torch.cuda.is_available())
        out["torch_version"] = torch.__version__
        if out["torch_cuda"]: out["torch_device"] = torch.cuda.get_device_name(0)
    except Exception as e: out["torch_error"] = str(e)
print(json.dumps(out, ensure_ascii=False))
'''
    try:
        output = subprocess.check_output([str(path), "-c", snippet], env=activated_python_env(path), text=True, timeout=60, errors="replace")
        result = json.loads(output.strip().splitlines()[-1])
    except Exception as exc:
        result = {"probe_error": str(exc), "packages": {}}
    result["path"] = str(path)
    return result


def activated_python_env(path: Path, base: dict[str, str] | None = None) -> dict[str, str]:
    """Approximate `conda run` DLL discovery for a directly invoked environment Python."""
    env = dict(base or os.environ)
    prefix = path.parent
    if (prefix / "conda-meta").is_dir():
        entries = [prefix, prefix / "Library" / "mingw-w64" / "bin", prefix / "Library" / "usr" / "bin", prefix / "Library" / "bin", prefix / "Scripts", prefix / "bin"]
        env["PATH"] = os.pathsep.join([str(item) for item in entries if item.exists()] + [env.get("PATH", "")])
        env["CONDA_PREFIX"] = str(prefix)
        env["CUDA_PATH"] = str(prefix / "Library")
    return env


def full_profile() -> dict[str, Any]:
    memory = memory_snapshot()
    disk = shutil.disk_usage(Path.cwd().anchor or Path.cwd())
    pythons = [probe_python(path) for path in candidate_pythons()]
    selected = next((item for item in pythons if item.get("cupy_cuda") or item.get("torch_cuda")), pythons[0] if pythons else None)
    return {
        "schema_version": 1,
        "captured_at": utc_now(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "cpu": {"logical": os.cpu_count() or 1, "physical": physical_cpu_count()},
        "memory": memory,
        "disk": {"free_gb": round(disk.free / GIB, 2), "total_gb": round(disk.total / GIB, 2)},
        "nvidia": nvidia_snapshot(),
        "current_python": {"path": sys.executable, "version": platform.python_version(), "packages": package_flags()},
        "python_candidates": pythons,
        "selected_compute_python": selected,
    }
