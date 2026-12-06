# -*- coding: utf-8 -*-
"""Boundary-law sensitivity checks for the water-activity route."""
from __future__ import annotations

import json
import time
from pathlib import Path

import wa_core as wa


ALT = Path(__file__).resolve().parent
OUT = ALT / "audit" / "wa-boundary-audit.json"


def run_case(**kwargs):
    t0 = time.perf_counter()
    r = wa.integrate(
        "mod_halsey", 1.5, 0.092, N=401, beta=2.5, end_days=6.0,
        rtol=1e-8, atol_T=1e-7, atol_C=1e-9, max_step_s=300.0,
        **kwargs,
    )
    return {
        "ok": bool(r["ok"]), "reached": bool(r.get("reached")),
        "t_dry_h": r.get("t_dry_h"), "nfev": int(r.get("nfe", 0)),
        "runtime_s": time.perf_counter() - t0,
    }


def main():
    original_h = wa.H_HEAT
    heat_and_lewis = []
    try:
        # H enters both surface heat exchange and the Lewis-derived h_m.
        for h in (12.5, 20.0, 25.0, 30.0, 37.5):
            wa.H_HEAT = h
            heat_and_lewis.append({"H_W_m2K": h, **run_case()})
    finally:
        wa.H_HEAT = original_h

    hm_only = []
    for multiplier in (0.5, 0.8, 1.0, 1.2, 2.0, 10.0, 30.0):
        hm_only.append({"hm_multiplier": multiplier, **run_case(hm_mult=multiplier)})

    _, tail_rh, _ = wa.ambient_from_w(wa.TAIL_W, wa.TAIL_T_C)
    hm_tail = wa.hm_lewis(wa.TAIL_T_C, wa.TAIL_T_C)
    payload = {
        "status": "completed",
        "model": "Modified Halsey; Ce=0.092; n=1.5; N=401",
        "tail_interpretation": {
            "w_kg_water_per_kg_dry_air": wa.TAIL_W,
            "converted_RH": tail_rh,
            "Lewis_hm_m_s": hm_tail,
            "ratio_to_appendix2_Robin_hm": hm_tail / 8e-7,
        },
        "H_coupled_heat_and_Lewis_mass_sensitivity": heat_and_lewis,
        "hm_multiplier_only_sensitivity": hm_only,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
