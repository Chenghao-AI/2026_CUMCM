from __future__ import annotations

import argparse
import copy
import csv
import json
import math
from pathlib import Path

import numpy as np

from optics import layer_reflectance, sic_index
from run_models import load_spectra, phase_baseline, predictions_for_candidate, robust_affine_fit


def profile_score(data, config, params, multibeam, band, series_ids=None, omit_block=None, exclude_outside=True):
    predictions = predictions_for_candidate("SiC", params, data, config, multibeam)
    total = 0.0
    count = 0
    lo, hi = band
    for series_id, prediction in predictions.items():
        if series_ids is not None and series_id not in series_ids:
            continue
        series = data[series_id]
        mask = (series["wavenumber"] >= lo) & (series["wavenumber"] <= hi) & ~series["qc_first"]
        if exclude_outside:
            mask &= ~series["qc_outside"]
        if omit_block is not None:
            block_lo, block_hi = omit_block
            mask &= ~((series["wavenumber"] >= block_lo) & (series["wavenumber"] < block_hi))
        idx = np.flatnonzero(mask)[:: int(config["search_stride"])]
        _, _, _, score = robust_affine_fit(
            prediction[idx], series["wavenumber"][idx], series["reflectance"][idx]
        )
        total += score * len(idx)
        count += len(idx)
    return total / count


def thickness_profile(data, config, base_params, multibeam, band, series_ids=None,
                      omit_block=None, exclude_outside=True, half_width=0.45, points=301):
    center = float(base_params["thickness_um"])
    grid = np.linspace(center - half_width, center + half_width, points)
    scores = []
    for thickness in grid:
        params = dict(base_params)
        params["thickness_um"] = float(thickness)
        scores.append(profile_score(data, config, params, multibeam, band, series_ids,
                                    omit_block, exclude_outside))
    scores = np.asarray(scores)
    best_index = int(np.argmin(scores))
    return {
        "thickness_um": float(grid[best_index]),
        "score": float(scores[best_index]),
        "grid_min_um": float(grid[0]),
        "grid_max_um": float(grid[-1]),
        "boundary_hit": bool(best_index in (0, len(grid) - 1)),
    }


def residual_diagnostics(predictions_path: Path):
    grouped = {}
    with predictions_path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            key = (row["sample"], row["model"], row["series_id"])
            grouped.setdefault(key, []).append(float(row["residual"]))
    output = []
    for key, values in grouped.items():
        residual = np.asarray(values)
        lag1 = float(np.corrcoef(residual[:-1], residual[1:])[0, 1])
        output.append({
            "sample": key[0], "model": key[1], "series_id": key[2],
            "mean": float(residual.mean()),
            "rmse": float(np.sqrt(np.mean(residual**2))),
            "mae": float(np.mean(np.abs(residual))),
            "max_abs": float(np.max(np.abs(residual))),
            "lag1_autocorrelation": lag1,
        })
    return output


def synthetic_recovery(data, config, base_params, seed):
    rng = np.random.default_rng(seed)
    synthetic = copy.deepcopy(data)
    truth = dict(base_params)
    truth["thickness_um"] = 7.4
    predictions = predictions_for_candidate("SiC", truth, data, config, False)
    for series_id, prediction in predictions.items():
        series = synthetic[series_id]
        series["reflectance"] = 0.92 * prediction + 0.025 + rng.normal(0.0, 0.0015, len(prediction))
    fitted = thickness_profile(synthetic, config, base_params, False, config["fit_band_cm1"],
                               half_width=0.5, points=501)
    return {
        "truth_um": 7.4,
        "recovered_um": fitted["thickness_um"],
        "absolute_error_um": abs(fitted["thickness_um"] - 7.4),
        "noise_sd_reflectance": 0.0015,
        "seed": seed,
    }


def multibeam_limit_test(config):
    v = np.linspace(1500.0, 4000.0, 600)
    c = config["sic"]
    n1 = sic_index(v, 450.0, 500.0, eps_inf=c["eps_inf"], to_cm1=c["to_cm1"],
                   lo_cm1=c["lo_cm1"], gamma_to_cm1=c["gamma_to_cm1"],
                   gamma_lo_cm1=c["gamma_lo_cm1"])
    double = layer_reflectance(v, 10.0, 7.4, n1, n1, multibeam=False)
    multi = layer_reflectance(v, 10.0, 7.4, n1, n1, multibeam=True)
    return {"max_abs_difference": float(np.max(np.abs(double - multi))), "expected": "approximately_zero"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--model-results", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--table", required=True, type=Path)
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    data = load_spectra(args.data)
    exp1 = json.loads(args.model_results.read_text(encoding="utf-8"))
    fits = {(x["sample"], x["model"]): x for x in exp1["fits"]}
    base_double = fits[("SiC", "double_beam")]["parameters"]
    base_multi = fits[("SiC", "multibeam")]["parameters"]

    scenarios = []
    for model, base, multi in (("double_beam", base_double, False), ("multibeam", base_multi, True)):
        for band in ((1200.0, 4000.0), (1500.0, 3500.0), (1800.0, 4000.0)):
            value = thickness_profile(data, config, base, multi, band)
            scenarios.append({"lane": "band", "model": model, "scenario": f"{band[0]:.0f}-{band[1]:.0f}", **value})
        for series_id in ("SiC_10deg", "SiC_15deg"):
            value = thickness_profile(data, config, base, multi, config["fit_band_cm1"], [series_id])
            scenarios.append({"lane": "angle", "model": model, "scenario": series_id, **value})

    for factor in (0.98, 1.02):
        perturbed = copy.deepcopy(config)
        perturbed["sic"]["eps_inf"] *= factor
        value = thickness_profile(data, perturbed, base_double, False, config["fit_band_cm1"])
        scenarios.append({"lane": "optical_parameter", "model": "double_beam",
                          "scenario": f"eps_inf_x{factor:.2f}", **value})

    for exclusion in (True, False):
        value = thickness_profile(data, config, base_double, False, config["fit_band_cm1"],
                                  exclude_outside=exclusion)
        scenarios.append({"lane": "qc", "model": "double_beam",
                          "scenario": "exclude_flagged" if exclusion else "include_flagged", **value})

    block_edges = np.linspace(config["fit_band_cm1"][0], config["fit_band_cm1"][1], 9)
    jackknife = []
    for i in range(8):
        value = thickness_profile(data, config, base_double, False, config["fit_band_cm1"],
                                  omit_block=(float(block_edges[i]), float(block_edges[i + 1])))
        value["omitted_cm1"] = [float(block_edges[i]), float(block_edges[i + 1])]
        jackknife.append(value)
    jk = np.asarray([x["thickness_um"] for x in jackknife])
    jk_mean = float(jk.mean())
    jk_se = float(math.sqrt((len(jk) - 1) / len(jk) * np.sum((jk - jk_mean) ** 2)))

    phase_index_sensitivity = []
    for series_id, series in data.items():
        if series["sample"] != "SiC":
            continue
        for factor in (0.98, 1.0, 1.02):
            cfg = copy.deepcopy(config)
            cfg["phase_baseline"]["sic_reference_index"] *= factor
            result = phase_baseline(series, cfg)
            phase_index_sensitivity.append({"series_id": series_id, "index_factor": factor,
                                            "thickness_fft_um": result["thickness_fft_um"],
                                            "thickness_hilbert_um": result["thickness_hilbert_um"]})

    bic = {
        sample: {
            "double_beam_ric": fits[(sample, "double_beam")]["ric"],
            "multibeam_ric": fits[(sample, "multibeam")]["ric"],
            "delta_multibeam_minus_double": fits[(sample, "multibeam")]["ric"] - fits[(sample, "double_beam")]["ric"],
        } for sample in ("SiC", "Si")
    }

    output = {
        "experiment_id": "EXP002",
        "baseline": {"SiC_phase": exp1["phase_baseline"], "SiC_double_beam_um": base_double["thickness_um"],
                     "SiC_multibeam_um": base_multi["thickness_um"]},
        "bic_ablation": bic,
        "profile_scenarios": scenarios,
        "jackknife_blocks": jackknife,
        "jackknife_summary": {"mean_um": jk_mean, "standard_error_um": jk_se,
                              "min_um": float(jk.min()), "max_um": float(jk.max()), "blocks": len(jk)},
        "phase_index_sensitivity": phase_index_sensitivity,
        "residual_diagnostics": residual_diagnostics(args.predictions),
        "synthetic_recovery": synthetic_recovery(data, config, base_double, int(config["seed"]) + 1),
        "multibeam_limit_test": multibeam_limit_test(config),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    with args.table.open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["lane", "model", "scenario", "thickness_um", "score", "grid_min_um", "grid_max_um", "boundary_hit"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows([{key: row.get(key, "") for key in fields} for row in scenarios])
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
