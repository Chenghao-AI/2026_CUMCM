from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from run_models import load_spectra, predictions_for_candidate


def affine_train(prediction, x, observed, center, span):
    xs = (x - center) / span
    design = np.column_stack([prediction, np.ones_like(x), xs])
    weights = np.ones_like(x)
    beta = np.zeros(3)
    scale = 1.0
    for _ in range(6):
        root = np.sqrt(weights)
        beta, *_ = np.linalg.lstsq(design * root[:, None], observed * root, rcond=None)
        residual = observed - design @ beta
        scale = 1.4826 * np.median(np.abs(residual - np.median(residual))) + 1e-9
        u = np.abs(residual) / (1.5 * scale)
        weights = np.ones_like(u)
        mask = u > 1.0
        weights[mask] = 1.0 / u[mask]
    return beta, scale


def score_fold(data, config, params, multibeam, holdout, stride=4, return_test=False):
    predictions = predictions_for_candidate(params.pop("_sample"), params, data, config, multibeam)
    params["_sample"] = next(iter(predictions)).split("_")[0]
    lo, hi = config["fit_band_cm1"]
    total = 0.0
    count = 0
    for series_id, prediction in predictions.items():
        series = data[series_id]
        v = series["wavenumber"]
        valid = (v >= lo) & (v <= hi) & ~series["qc_first"] & ~series["qc_outside"]
        test = valid & (v >= holdout[0]) & (v < holdout[1])
        train = valid & ~test
        train_idx = np.flatnonzero(train)[::stride]
        test_idx = np.flatnonzero(test)[::stride]
        center = (lo + hi) / 2.0
        span = hi - lo
        beta, scale = affine_train(prediction[train_idx], v[train_idx], series["reflectance"][train_idx], center, span)
        idx = test_idx if return_test else train_idx
        xs = (v[idx] - center) / span
        fitted = beta[0] * prediction[idx] + beta[1] + beta[2] * xs
        residual = series["reflectance"][idx] - fitted
        clipped = np.minimum(residual**2, (3.0 * scale) ** 2)
        total += float(np.sum(clipped)); count += len(idx)
    return total / count


def fit_fold(data, config, sample, base_params, multibeam, holdout):
    center = base_params["thickness_um"]
    best = None
    for thickness in np.linspace(center - 0.18, center + 0.18, 181):
        params = dict(base_params); params["thickness_um"] = float(thickness); params["_sample"] = sample
        score = score_fold(data, config, params, multibeam, holdout)
        item = (score, float(thickness))
        if best is None or item < best:
            best = item
    _, thickness = best
    params = dict(base_params); params["thickness_um"] = thickness; params["_sample"] = sample
    test_score = score_fold(data, config, params, multibeam, holdout, return_test=True)
    return {"holdout_cm1": list(holdout), "train_thickness_um": thickness,
            "heldout_robust_loss": test_score}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--model-results", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    data = load_spectra(args.data)
    results = json.loads(args.model_results.read_text(encoding="utf-8"))
    fits = {(fit["sample"], fit["model"]): fit for fit in results["fits"]}
    edges = np.linspace(config["fit_band_cm1"][0], config["fit_band_cm1"][1], 6)
    output = []
    for sample in ("SiC", "Si"):
        for model, multibeam in (("double_beam", False), ("multibeam", True)):
            base = fits[(sample, model)]["parameters"]
            folds = [fit_fold(data, config, sample, base, multibeam,
                              (float(edges[i]), float(edges[i + 1]))) for i in range(5)]
            output.append({"sample": sample, "model": model, "folds": folds,
                           "mean_heldout_robust_loss": float(np.mean([x["heldout_robust_loss"] for x in folds])),
                           "thickness_range_um": [min(x["train_thickness_um"] for x in folds),
                                                  max(x["train_thickness_um"] for x in folds)]})
    document = {"experiment_id": "EXP006",
                "design": "five_contiguous_band_holdouts; thickness and angle-specific nuisance refit on training; optical parameters fixed from EXP001",
                "results": output}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(document, ensure_ascii=False))


if __name__ == "__main__":
    main()
