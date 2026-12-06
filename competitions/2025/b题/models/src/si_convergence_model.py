from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from optics import layer_reflectance, si_drude_index
from run_models import load_spectra, robust_affine_fit


BOUNDS = np.array([
    [2.8, 4.0],      # thickness / um
    [0.0, 1800.0],   # epitaxial-layer plasma wavenumber / cm^-1
    [800.0, 8000.0], # substrate plasma wavenumber / cm^-1
    [1.0, 4000.0],   # epitaxial-layer damping wavenumber / cm^-1
    [1.0, 4000.0],   # substrate damping wavenumber / cm^-1
])


def mask_for(series: dict, band: tuple[float, float], exclude: tuple[float, float] | None = None):
    v = series["wavenumber"]
    mask = (v >= band[0]) & (v <= band[1]) & ~series["qc_first"]
    if exclude is not None:
        mask &= ~((v >= exclude[0]) & (v < exclude[1]))
    return mask


def physical_prediction(series: dict, params: np.ndarray, model: str, eps_inf: float):
    v = series["wavenumber"]
    d = float(params[0])
    if model == "constant_airy":
        n = np.full_like(v, math.sqrt(eps_inf), dtype=complex)
        return layer_reflectance(v, float(series["angle"]), d, n, np.ones_like(n), multibeam=True)
    n1 = si_drude_index(v, float(params[1]), float(params[3]), eps_inf=eps_inf)
    n2 = si_drude_index(v, float(params[2]), float(params[4]), eps_inf=eps_inf)
    return layer_reflectance(v, float(series["angle"]), d, n1, n2,
                             multibeam=(model == "drude_airy"))


def score(params, model, data, band, stride, eps_inf, exclude=None):
    total = 0.0
    count = 0
    for series in data.values():
        if series["sample"] != "Si":
            continue
        idx = np.flatnonzero(mask_for(series, band, exclude))[::stride]
        pred = physical_prediction(series, params, model, eps_inf)[idx]
        _, residual, beta, _ = robust_affine_fit(pred, series["wavenumber"][idx], series["reflectance"][idx])
        # Do not clip the physical residual here.  Clipping can misclassify the
        # large, genuine low-wavenumber oscillations as outliers and reward a
        # visually non-convergent model.
        total += float(np.sum(residual**2))
        if beta[0] <= 0:
            total += 1e3 * len(idx)
        count += len(idx)
    return total / count


def optimize_constant(data, band, eps_inf, exclude=None):
    grid = np.linspace(BOUNDS[0, 0], BOUNDS[0, 1], 1201)
    values = [(score(np.array([d]), "constant_airy", data, band, 6, eps_inf, exclude), d) for d in grid]
    _, d0 = min(values)
    fine = np.linspace(d0 - 0.004, d0 + 0.004, 161)
    return np.array([min(fine, key=lambda d: score(np.array([d]), "constant_airy", data, band, 3, eps_inf, exclude))])


def optimize_drude(data, band, eps_inf, model, seed, exclude=None, n_random=2600):
    rng = np.random.default_rng(seed)
    best = (float("inf"), None)
    # Broad, physics-bounded multistart search.  Log sampling is used only for damping.
    for _ in range(n_random):
        candidate = np.array([
            rng.uniform(*BOUNDS[0]), rng.uniform(*BOUNDS[1]), rng.uniform(*BOUNDS[2]),
            np.exp(rng.uniform(np.log(BOUNDS[3, 0]), np.log(BOUNDS[3, 1]))),
            np.exp(rng.uniform(np.log(BOUNDS[4, 0]), np.log(BOUNDS[4, 1]))),
        ])
        value = score(candidate, model, data, band, 8, eps_inf, exclude)
        if value < best[0]:
            best = (value, candidate)
    current = best[1]
    steps = np.array([0.10, 260.0, 520.0, 240.0, 240.0])
    trace = []
    for iteration in range(11):
        candidates = []
        for j in range(5):
            for delta in np.linspace(-steps[j], steps[j], 11):
                trial = current.copy()
                trial[j] = np.clip(trial[j] + delta, BOUNDS[j, 0], BOUNDS[j, 1])
                candidates.append((score(trial, model, data, band, 6, eps_inf, exclude), trial.copy()))
        value, current = min(candidates, key=lambda item: item[0])
        trace.append({"iteration": iteration + 1, "search_loss": float(value),
                      "parameters": current.tolist()})
        steps *= 0.55
    return current, trace


def evaluate_full(params, model, data, band, eps_inf):
    rows = []
    rss = 0.0
    squared_total = 0.0
    n = 0
    nuisance = {}
    per_series = {}
    for series_id, series in data.items():
        if series["sample"] != "Si":
            continue
        idx = np.flatnonzero(mask_for(series, band))
        v = series["wavenumber"][idx]
        observed = series["reflectance"][idx]
        raw = physical_prediction(series, params, model, eps_inf)[idx]
        fitted, residual, beta, _ = robust_affine_fit(raw, v, observed)
        nuisance[series_id] = {"scale": float(beta[0]), "offset": float(beta[1]),
                               "linear_baseline": float(beta[2])}
        rss += float(np.sum(residual**2))
        squared_total += float(np.sum(residual**2))
        n += len(v)
        per_series[series_id] = {"rmse": float(np.sqrt(np.mean(residual**2))),
                                 "correlation": float(np.corrcoef(observed, fitted)[0, 1])}
        rows.extend((model, series_id, float(x), float(y), float(f), float(r))
                    for x, y, f, r in zip(v, observed, fitted, residual))
    k_physical = 1 if model == "constant_airy" else 5
    k = k_physical + 3 * len(nuisance)
    mean_squared_residual = squared_total / n
    return {
        "model": model, "parameters": [float(x) for x in params], "nuisance": nuisance,
        "n": n, "rss": rss, "rmse": math.sqrt(rss / n),
        "mean_squared_residual": mean_squared_residual,
        "comparison_ic": n * math.log(mean_squared_residual) + k * math.log(n),
        "per_series": per_series,
    }, rows


def heldout_score(params, model, data, band, holdout, eps_inf):
    total = 0.0
    count = 0
    for series in data.values():
        if series["sample"] != "Si":
            continue
        valid = mask_for(series, band)
        test = valid & (series["wavenumber"] >= holdout[0]) & (series["wavenumber"] < holdout[1])
        train = valid & ~test
        train_idx = np.flatnonzero(train)
        test_idx = np.flatnonzero(test)
        raw = physical_prediction(series, params, model, eps_inf)
        x_train = series["wavenumber"][train_idx]
        y_train = series["reflectance"][train_idx]
        center = float(x_train.mean())
        span = float(x_train.max() - x_train.min())
        design = np.column_stack([raw[train_idx], np.ones_like(x_train), (x_train - center) / span])
        weights = np.ones_like(x_train)
        scale = 1.0
        for _ in range(6):
            root = np.sqrt(weights)
            beta, *_ = np.linalg.lstsq(design * root[:, None], y_train * root, rcond=None)
            residual_train = y_train - design @ beta
            scale = 1.4826 * np.median(np.abs(residual_train - np.median(residual_train))) + 1e-9
            u = np.abs(residual_train) / (1.5 * scale)
            weights = np.where(u <= 1.0, 1.0, 1.0 / u)
        x = series["wavenumber"][test_idx]
        xs = (x - center) / span
        fitted = beta[0] * raw[test_idx] + beta[1] + beta[2] * xs
        residual = series["reflectance"][test_idx] - fitted
        total += float(np.sum(residual**2))
        count += len(test_idx)
    return total / count


def convergence_table(rows, bins):
    output = {}
    for model in sorted({row[0] for row in rows}):
        output[model] = {}
        for series_id in sorted({row[1] for row in rows if row[0] == model}):
            selected = [r for r in rows if r[0] == model and r[1] == series_id]
            x = np.array([r[2] for r in selected]); observed = np.array([r[3] for r in selected]); fitted = np.array([r[4] for r in selected])
            values = []
            for lo, hi in zip(bins[:-1], bins[1:]):
                m = (x >= lo) & (x < hi)
                values.append({"band_cm1": [lo, hi],
                               "observed_p95_p05": float(np.quantile(observed[m], .95) - np.quantile(observed[m], .05)),
                               "fitted_p95_p05": float(np.quantile(fitted[m], .95) - np.quantile(fitted[m], .05))})
            output[model][series_id] = values
    return output


def plasma_to_density(plasma_cm1, effective_mass_ratio):
    charge = 1.602176634e-19
    eps0 = 8.8541878128e-12
    electron_mass = 9.1093837015e-31
    c = 299792458.0
    omega = 2.0 * math.pi * c * 100.0 * plasma_cm1
    density_m3 = omega**2 * eps0 * effective_mass_ratio * electron_mass / charge**2
    return density_m3 / 1e6


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20250903)
    args = parser.parse_args()
    data = load_spectra(args.data)
    band = (450.0, 4000.0)
    eps_inf = 11.704
    seeds = [args.seed, args.seed + 17, args.seed + 101]

    constant = optimize_constant(data, band, eps_inf)
    double, double_trace = optimize_drude(data, band, eps_inf, "drude_double", seeds[0])
    multistart = []
    for seed in seeds:
        params, trace = optimize_drude(data, band, eps_inf, "drude_airy", seed)
        multistart.append({"seed": seed, "parameters": params.tolist(),
                           "search_mse": float(score(params, "drude_airy", data, band, 1, eps_inf)),
                           "trace": trace})
    best_start = min(multistart, key=lambda item: item["search_mse"])
    airy = np.array(best_start["parameters"])

    summaries = []
    prediction_rows = []
    for params, model in ((constant, "constant_airy"), (double, "drude_double"), (airy, "drude_airy")):
        summary, rows = evaluate_full(params, model, data, band, eps_inf)
        summaries.append(summary); prediction_rows.extend(rows)
    by_model = {item["model"]: item for item in summaries}

    edges = np.linspace(band[0], band[1], 6)
    holdouts = []
    for i in range(5):
        holdout = (float(edges[i]), float(edges[i + 1]))
        base = optimize_constant(data, band, eps_inf, exclude=holdout)
        main, _ = optimize_drude(data, band, eps_inf, "drude_airy", seeds[i % len(seeds)] + 1000 + i,
                                 exclude=holdout, n_random=900)
        holdouts.append({"holdout_cm1": list(holdout),
                         "constant_airy": {"thickness_um": float(base[0]),
                                           "loss": heldout_score(base, "constant_airy", data, band, holdout, eps_inf)},
                         "drude_airy": {"thickness_um": float(main[0]),
                                        "loss": heldout_score(main, "drude_airy", data, band, holdout, eps_inf)}})

    profile = []
    for d in np.linspace(airy[0] - 0.08, airy[0] + 0.08, 81):
        params = airy.copy(); params[0] = d
        profile.append({"thickness_um": float(d),
                        "mean_squared_residual": float(score(params, "drude_airy", data, band, 1, eps_inf))})

    bins = [450.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0, 3500.0, 4000.1]
    concentrations = {
        "assumed_conductivity_effective_mass_ratio": 0.26,
        "epilayer_equivalent_carrier_density_cm3": plasma_to_density(airy[1], 0.26),
        "substrate_equivalent_carrier_density_cm3": plasma_to_density(airy[2], 0.26),
        "interpretation": "equivalent density under a single effective-mass assumption; not Hall-calibrated",
    }
    document = {
        "experiment_id": "EXP008", "fit_band_cm1": list(band), "eps_inf": eps_inf,
        "parameter_order": ["thickness_um", "epi_plasma_cm1", "substrate_plasma_cm1", "epi_damping_cm1", "substrate_damping_cm1"],
        "models": summaries,
        "comparisons": {
            "drude_airy_delta_ic_vs_constant_airy": by_model["drude_airy"]["comparison_ic"] - by_model["constant_airy"]["comparison_ic"],
            "drude_airy_delta_ic_vs_drude_double": by_model["drude_airy"]["comparison_ic"] - by_model["drude_double"]["comparison_ic"],
            "drude_airy_rmse_reduction_vs_constant": 1.0 - by_model["drude_airy"]["rmse"] / by_model["constant_airy"]["rmse"],
        },
        "multistart": multistart, "double_beam_trace": double_trace,
        "five_contiguous_holdouts": holdouts, "conditional_thickness_profile": profile,
        "convergence_amplitudes": convergence_table(prediction_rows, bins),
        "equivalent_carrier_density": concentrations,
        "limitations": [
            "two angles share the same specimen and optical constants",
            "carrier density conversion depends on effective mass and is not externally calibrated",
            "affine calibration terms remain nuisance parameters",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
    with args.predictions.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["model", "series_id", "wavenumber_cm1", "observed_reflectance", "fitted_reflectance", "residual"])
        writer.writerows(prediction_rows)
    print(json.dumps({"output": str(args.output), "comparisons": document["comparisons"],
                      "best_parameters": airy.tolist(), "holdouts": holdouts}, ensure_ascii=False))


if __name__ == "__main__":
    main()
