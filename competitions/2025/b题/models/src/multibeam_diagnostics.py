from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from optics import _cosine_in_medium, _interface_coefficients, layer_reflectance, sic_index


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--model-results", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    results = json.loads(args.model_results.read_text(encoding="utf-8"))
    params = next(x["parameters"] for x in results["fits"] if x["sample"] == "SiC" and x["model"] == "double_beam")
    lo, hi = config["fit_band_cm1"]
    v = np.linspace(lo, hi, 3000)
    c = config["sic"]
    n1 = sic_index(v, params["epi_plasma_cm1"], params["plasma_damping_cm1"],
                   eps_inf=c["eps_inf"], to_cm1=c["to_cm1"], lo_cm1=c["lo_cm1"],
                   gamma_to_cm1=c["gamma_to_cm1"], gamma_lo_cm1=c["gamma_lo_cm1"])
    n2 = sic_index(v, params["sub_plasma_cm1"], params["plasma_damping_cm1"],
                   eps_inf=c["eps_inf"], to_cm1=c["to_cm1"], lo_cm1=c["lo_cm1"],
                   gamma_to_cm1=c["gamma_to_cm1"], gamma_lo_cm1=c["gamma_lo_cm1"])
    diagnostics = []
    for angle in (10.0, 15.0):
        theta = np.deg2rad(angle)
        n0 = np.ones_like(v, dtype=complex)
        c0 = np.full_like(v, np.cos(theta), dtype=complex)
        c1 = _cosine_in_medium(1.0 + 0j, float(np.sin(theta)), n1)
        c2 = _cosine_in_medium(1.0 + 0j, float(np.sin(theta)), n2)
        beta = 2.0 * np.pi * v * params["thickness_um"] * 1e-4 * n1 * c1
        factors = []
        for pol in ("s", "p"):
            r01 = _interface_coefficients(n0, c0, n1, c1, pol)
            r12 = _interface_coefficients(n1, c1, n2, c2, pol)
            factors.append(np.abs(r01 * r12 * np.exp(2j * beta)))
        roundtrip = np.concatenate(factors)
        double = layer_reflectance(v, angle, params["thickness_um"], n1, n2, multibeam=False)
        multi = layer_reflectance(v, angle, params["thickness_um"], n1, n2, multibeam=True)
        difference = np.abs(multi - double)
        diagnostics.append({
            "angle_deg": angle,
            "roundtrip_factor_median": float(np.median(roundtrip)),
            "roundtrip_factor_p95": float(np.quantile(roundtrip, 0.95)),
            "roundtrip_factor_max": float(np.max(roundtrip)),
            "same_parameter_reflectance_difference_median": float(np.median(difference)),
            "same_parameter_reflectance_difference_p95": float(np.quantile(difference, 0.95)),
            "same_parameter_reflectance_difference_max": float(np.max(difference)),
        })
    result = {
        "experiment_id": "EXP004",
        "fit_band_cm1": [lo, hi],
        "thickness_um": params["thickness_um"],
        "diagnostics": diagnostics,
        "interpretation_rule": "higher orders are material only when the coherent roundtrip factor and resulting reflectance correction are non-negligible relative to measurement/model error",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
