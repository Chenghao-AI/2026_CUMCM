# -*- coding: utf-8 -*-
"""Independent numerical audit of the water-activity route.

All generated evidence is written below ``alternative/audit``.  The script
reads the accepted project inputs and primary Robin solver but never writes
outside ``alternative``.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import numpy as np


ALT = Path(__file__).resolve().parent
PROJECT = ALT.parent
AUDIT = ALT / "audit"
AUDIT.mkdir(exist_ok=True)
sys.path.insert(0, str(ALT))

import wa_core as wa


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def finite(value):
    return None if value is None or not math.isfinite(float(value)) else float(value)


def scan_audit():
    rows = []
    pooled = []
    for model in wa.MODELS:
        path = ALT / "scan" / f"scan_{model}.csv"
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            data = list(csv.DictReader(handle))
        ok = [r for r in data if r.get("ok") == "1" and r.get("t_dry_h")]
        times = np.array([float(r["t_dry_h"]) for r in ok])
        pooled.extend(times.tolist())
        ce_values = sorted({float(r["Ce"]) for r in ok})
        by_ce = {}
        for ce in ce_values:
            vals = np.array([float(r["t_dry_h"]) for r in ok if abs(float(r["Ce"]) - ce) < 1e-12])
            by_ce[f"{ce:.3f}"] = {
                "min_h": float(vals.min()), "max_h": float(vals.max()),
                "range_h": float(np.ptp(vals)), "count": int(vals.size),
            }
        in_target = int(np.count_nonzero((times >= 48.0) & (times <= 72.0)))
        rows.append({
            "model": model,
            "successful": len(ok),
            "time_min_h": float(times.min()),
            "time_max_h": float(times.max()),
            "time_range_h": float(np.ptp(times)),
            "within_48_72_count": in_target,
            "within_48_72_fraction": in_target / len(ok),
            "by_Ce": by_ce,
        })
    arr = np.asarray(pooled)
    return {
        "models": rows,
        "pooled": {
            "count": int(arr.size), "min_h": float(arr.min()), "max_h": float(arr.max()),
            "range_h": float(np.ptp(arr)),
            "within_48_72_fraction": float(np.mean((arr >= 48.0) & (arr <= 72.0))),
        },
    }


def equilibrium_and_shape_audit():
    selected_n = {
        "oswin": 0.55, "henderson": 1.6, "mod_henderson": 1.6,
        "mod_halsey": 1.5, "mod_chungpfost": 8.0, "mod_oswin": 1.5,
    }
    # Prefer the exact chosen values recorded by fidelity runs.
    for model in wa.MODELS:
        p = ALT / "fidelity" / f"fid_{model}.json"
        if p.exists():
            selected_n[model] = float(json.loads(p.read_text(encoding="utf-8"))["n"])
    out = []
    for model, n in selected_n.items():
        s, rh = wa.scale_from_Ce(model, 0.092, n)
        theta = {"s": s, "n": n, "t2": 0.0}
        ce_back = wa.equilibrium_Ce(model, theta)
        c = np.geomspace(1e-4, 2.55, 3000)
        aw = wa.water_activity(model, c, wa.TAIL_T_C, theta)
        out.append({
            "model": model, "n": n, "anchor_RH": rh,
            "recovered_Ce": ce_back, "anchor_abs_error": abs(ce_back - 0.092),
            "aw_min": float(aw.min()), "aw_max": float(aw.max()),
            "monotone_non_decreasing": bool(np.all(np.diff(aw) >= -1e-12)),
        })
    return out


def water_activity_rerun_and_balance():
    fid = json.loads((ALT / "fidelity" / "fid_mod_halsey.json").read_text(encoding="utf-8"))
    reference = float(fid["grids"]["1601"]["t_dry_h"])
    start = time.perf_counter()
    result = wa.integrate(
        "mod_halsey", 1.5, 0.092, N=1601, beta=2.5, end_days=6.0,
        rtol=1e-9, atol_T=1e-8, atol_C=1e-10, max_step_s=300.0,
        return_sol=True,
    )
    elapsed = time.perf_counter() - start
    if not result["ok"] or not result["reached"]:
        raise RuntimeError(f"water-activity rerun failed: {result}")
    finish = float(result["t_dry_s"])
    sol, r = result["sol"], result["r"]
    # One-minute quadrature is much finer than the solver max step and is used
    # only as an independent integral check of the conservative semi-discretization.
    times = np.unique(np.r_[np.arange(0.0, finish, 60.0), finish])
    T, C = wa.sample_fields(sol, r, times)
    _, _, V, _, _ = wa.stretched_grid(1601, 2.5)
    inventory = 2.0 * math.pi * wa.RHO_D * (C @ V)
    env = wa.load_environment(PROJECT / "data" / "processed" / "environment.csv")
    theta = result["theta"]
    flux = np.empty(times.size)
    for i, t in enumerate(times):
        tinf, w = env(float(t))
        aw_s = float(wa.water_activity("mod_halsey", C[i, -1:], T[i, -1], theta)[0])
        rvs = aw_s * float(wa.p_sat_pa(T[i, -1])) / (wa.R_V * (T[i, -1] + 273.15))
        rvi, _, _ = wa.ambient_from_w(w, tinf)
        flux[i] = wa.hm_lewis(T[i, -1], tinf) * (rvs - rvi)
    dt = np.diff(times)
    cumulative_out = np.r_[0.0, np.cumsum(2.0 * math.pi * wa.R_M * 0.5 * (flux[:-1] + flux[1:]) * dt)]
    balance = inventory + cumulative_out - inventory[0]
    total_loss = inventory[0] - inventory[-1]
    profile_checks = {
        "moisture_min": float(C.min()), "moisture_max": float(C.max()),
        "temperature_min_C": float(T.min()), "temperature_max_C": float(T.max()),
        "center_is_global_max_at_finish": bool(np.argmax(C[-1]) == 0),
        "finish_max_moisture": float(C[-1].max()),
        "finish_surface_moisture": float(C[-1, -1]),
        "all_finite": bool(np.all(np.isfinite(T)) and np.all(np.isfinite(C))),
    }
    return {
        "model": "mod_halsey", "nodes": 1601,
        "reference_t_dry_h": reference,
        "rerun_t_dry_h": float(result["t_dry_h"]),
        "absolute_reproduction_error_h": abs(float(result["t_dry_h"]) - reference),
        "runtime_s": elapsed, "nfev": int(result["nfe"]),
        "mass_balance_max_abs_kg_per_m": float(np.max(np.abs(balance))),
        "mass_balance_relative_to_total_loss": float(np.max(np.abs(balance)) / max(total_loss, 1e-30)),
        "quadrature_step_s": 60.0,
        "profiles": profile_checks,
    }


def robin_rerun():
    solver = load_module(PROJECT / "models" / "src" / "drying_solver.py", "accepted_drying_solver")
    summary_path = PROJECT / "experiments" / "results" / "model-summary.json"
    accepted = json.loads(summary_path.read_text(encoding="utf-8"))
    start = time.perf_counter()
    result = solver.solve_case(
        PROJECT, 3, nodes=1601, latent=False, end_time_s=4 * 86400.0,
        stop_at_dry=True, max_step_s=180.0, rtol=5e-7,
    )
    elapsed = time.perf_counter() - start
    actual = result.finish_time_s / 3600.0
    expected = float(accepted["q3_finish_time_h"])
    return {
        "model": "Robin", "nodes": 1601,
        "accepted_t_dry_h": expected, "rerun_t_dry_h": actual,
        "absolute_reproduction_error_h": abs(actual - expected),
        "runtime_s": elapsed, "nfev": int(result.result.nfev),
    }


def sensitivity_audit():
    path = ALT / "fidelity" / "sensitivity.csv"
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    parsed = []
    for r in rows:
        # The production file stores the numeric level inside strings such as
        # ``Ce=0.092`` and ``w=0.04986``.
        numeric_level = float(r["tag"].split("=", 1)[1])
        parsed.append({**r, "level": numeric_level, "t_dry_h": float(r["t_dry_h"])})
    groups = {}
    for r in parsed:
        groups.setdefault(r["group"], []).append(r)
    out = {}
    for factor, vals in groups.items():
        t = np.array([v["t_dry_h"] for v in vals])
        out[factor] = {
            "min_h": float(t.min()), "max_h": float(t.max()), "range_h": float(np.ptp(t)),
            "levels": [{"level": v["level"], "t_dry_h": v["t_dry_h"]} for v in vals],
        }
    return out


def main():
    payload = {
        "status": "completed",
        "generated_at_local": time.strftime("%Y-%m-%d %H:%M:%S"),
        "water_activity_reproduction_and_balance": water_activity_rerun_and_balance(),
        "robin_reproduction": robin_rerun(),
        "equilibrium_and_shape": equilibrium_and_shape_audit(),
        "scan_identifiability": scan_audit(),
        "recorded_sensitivity": sensitivity_audit(),
    }
    (AUDIT / "wa-route-audit.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
