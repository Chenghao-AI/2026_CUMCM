from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from optics import _cosine_in_medium, _interface_coefficients, _interface_transmission, sic_index
from run_models import load_spectra, robust_affine_fit


def reflectance(v, angle, thickness_um, n1, n2, coherence):
    n0 = np.ones_like(v, dtype=complex)
    theta = np.deg2rad(angle)
    c0 = np.full_like(v, np.cos(theta), dtype=complex)
    c1 = _cosine_in_medium(1.0 + 0j, float(np.sin(theta)), n1)
    c2 = _cosine_in_medium(1.0 + 0j, float(np.sin(theta)), n2)
    phase = np.exp(4j * np.pi * v * thickness_um * 1e-4 * n1 * c1)
    values = []
    for pol in ("s", "p"):
        r01 = _interface_coefficients(n0, c0, n1, c1, pol)
        r12 = _interface_coefficients(n1, c1, n2, c2, pol)
        t01 = _interface_transmission(n0, c0, n1, c1, pol)
        t10 = _interface_transmission(n1, c1, n0, c0, pol)
        amplitude = r01 + t01 * t10 * r12 * phase / (1.0 + coherence * r01 * r12 * phase)
        values.append(np.abs(amplitude) ** 2)
    return np.real(0.5 * (values[0] + values[1]))


def build_cache(sample, data, config, base_params, stride):
    lo, hi = config["fit_band_cm1"]
    cache = []
    for series in data.values():
        if series["sample"] != sample:
            continue
        v = series["wavenumber"]
        if sample == "SiC":
            c = config["sic"]
            n1 = sic_index(v, base_params["epi_plasma_cm1"], base_params["plasma_damping_cm1"],
                           eps_inf=c["eps_inf"], to_cm1=c["to_cm1"], lo_cm1=c["lo_cm1"],
                           gamma_to_cm1=c["gamma_to_cm1"], gamma_lo_cm1=c["gamma_lo_cm1"])
            n2 = sic_index(v, base_params["sub_plasma_cm1"], base_params["plasma_damping_cm1"],
                           eps_inf=c["eps_inf"], to_cm1=c["to_cm1"], lo_cm1=c["lo_cm1"],
                           gamma_to_cm1=c["gamma_to_cm1"], gamma_lo_cm1=c["gamma_lo_cm1"])
        else:
            n1 = np.full_like(v, config["si"]["refractive_index"], dtype=complex)
            n2 = np.ones_like(v, dtype=complex)
        mask = (v >= lo) & (v <= hi) & ~series["qc_first"] & ~series["qc_outside"]
        idx = np.flatnonzero(mask)[::stride]
        cache.append((v[idx], series["reflectance"][idx], float(series["angle"]), n1[idx], n2[idx]))
    return cache


def evaluate(cache, thickness, coherence):
    rss = 0.0
    robust_total = 0.0
    count = 0
    for v, observed, angle, n1, n2 in cache:
        pred = reflectance(v, angle, thickness, n1, n2, coherence)
        _, residual, _, score = robust_affine_fit(pred, v, observed)
        rss += float(np.sum(residual**2))
        robust_total += score * len(v)
        count += len(v)
    return robust_total / count, rss, count


def fit_sample(sample, data, config, base_params, center):
    stride = int(config["search_stride"])
    cache = build_cache(sample, data, config, base_params, stride)
    best = None
    for coherence in np.linspace(0.0, 1.0, 11):
        for thickness in np.linspace(center - 0.25, center + 0.25, 101):
            robust_loss, _, _ = evaluate(cache, float(thickness), float(coherence))
            item = (robust_loss, float(thickness), float(coherence))
            if best is None or item < best:
                best = item
    _, d0, c0 = best
    for coherence in np.linspace(max(0.0, c0 - 0.10), min(1.0, c0 + 0.10), 21):
        for thickness in np.linspace(d0 - 0.03, d0 + 0.03, 61):
            robust_loss, _, _ = evaluate(cache, float(thickness), float(coherence))
            item = (robust_loss, float(thickness), float(coherence))
            if item < best:
                best = item
    _, thickness, coherence = best
    full_cache = build_cache(sample, data, config, base_params, 1)
    robust_loss, rss, n = evaluate(full_cache, thickness, coherence)
    k = (4 if sample == "SiC" else 1) + 1 + 6
    bic = n * math.log(rss / n) + k * math.log(n)
    ric = n * math.log(robust_loss) + k * math.log(n)
    return {"sample": sample, "thickness_um": thickness, "coherence_retention": coherence,
            "n": n, "rss": rss, "rmse": math.sqrt(rss / n),
            "descriptive_bic_from_rss": bic, "robust_loss": robust_loss, "ric": ric}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--model-results", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    data = load_spectra(args.data)
    exp1 = json.loads(args.model_results.read_text(encoding="utf-8"))
    fits = {(x["sample"], x["model"]): x for x in exp1["fits"]}
    output = []
    for sample in ("SiC", "Si"):
        base = fits[(sample, "double_beam")]
        result = fit_sample(sample, data, config, base["parameters"], base["parameters"]["thickness_um"])
        result["ric_difference_vs_double"] = result["ric"] - base["ric"]
        output.append(result)
    document = {"experiment_id": "EXP005", "model": "partially_coherent_higher_order_series",
                "coherence_scale": {"0": "double_beam_limit", "1": "fully_coherent_Airy_limit"},
                "fits": output}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(document, ensure_ascii=False))


if __name__ == "__main__":
    main()
