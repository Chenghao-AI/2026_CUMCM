from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from optics import layer_reflectance, sic_index


PROJECT = Path(__file__).resolve().parents[2]


def load_spectra(path: Path) -> dict[str, dict[str, np.ndarray | float | str]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            grouped.setdefault(row["series_id"], []).append(row)
    result = {}
    for series_id, rows in grouped.items():
        result[series_id] = {
            "series_id": series_id,
            "sample": rows[0]["sample"],
            "angle": float(rows[0]["incidence_deg"]),
            "wavenumber": np.array([float(row["wavenumber_cm1"]) for row in rows]),
            "reflectance": np.array([float(row["reflectance_pct"]) / 100.0 for row in rows]),
            "qc_first": np.array([int(row["qc_first_point_zero"]) for row in rows], dtype=bool),
            "qc_outside": np.array([int(row["qc_reflectance_outside_0_100"]) for row in rows], dtype=bool),
        }
    return result


def analytic_signal(values: np.ndarray) -> np.ndarray:
    n = len(values)
    spectrum = np.fft.fft(values)
    multiplier = np.zeros(n)
    multiplier[0] = 1.0
    if n % 2 == 0:
        multiplier[1 : n // 2] = 2.0
        multiplier[n // 2] = 1.0
    else:
        multiplier[1 : (n + 1) // 2] = 2.0
    return np.fft.ifft(spectrum * multiplier)


def phase_baseline(
    series: dict[str, np.ndarray | float | str], config: dict
) -> dict[str, float]:
    v = series["wavenumber"]
    y = series["reflectance"]
    lo, hi = config["fit_band_cm1"]
    mask = (v >= lo) & (v <= hi) & ~series["qc_first"]
    x = v[mask]
    signal = y[mask]
    centered = (x - x.mean()) / (x.max() - x.min())
    degree = config["phase_baseline"]["polynomial_degree"]
    trend = np.polyval(np.polyfit(centered, signal, degree), centered)
    residual = signal - trend

    windowed = residual * np.hanning(len(residual))
    factor = config["phase_baseline"]["zero_pad_factor"]
    nfft = 1 << int(math.ceil(math.log2(len(residual) * factor)))
    frequencies = np.fft.rfftfreq(nfft, d=float(np.median(np.diff(x))))
    amplitude = np.abs(np.fft.rfft(windowed, n=nfft))
    key = "sic_period_range_cm1" if series["sample"] == "SiC" else "si_period_range_cm1"
    pmin, pmax = config["phase_baseline"][key]
    valid = (frequencies >= 1.0 / pmax) & (frequencies <= 1.0 / pmin)
    indices = np.flatnonzero(valid)
    peak_index = int(indices[np.argmax(amplitude[indices])])
    frequency = float(frequencies[peak_index])

    analytic = analytic_signal(residual)
    phase = np.unwrap(np.angle(analytic))
    envelope = np.abs(analytic)
    keep = envelope >= np.quantile(envelope, 0.25)
    phase_slope = float(np.polyfit(x[keep], phase[keep], 1, w=envelope[keep])[0])
    hilbert_frequency = abs(phase_slope) / (2.0 * np.pi)

    nref_key = "sic_reference_index" if series["sample"] == "SiC" else "si_reference_index"
    nref = config["phase_baseline"][nref_key]
    qref = math.sqrt(nref**2 - math.sin(math.radians(float(series["angle"]))) ** 2)
    d_fft_um = frequency / (2.0 * qref) * 1e4
    d_hilbert_um = hilbert_frequency / (2.0 * qref) * 1e4
    return {
        "period_fft_cm1": 1.0 / frequency,
        "period_hilbert_cm1": 1.0 / hilbert_frequency,
        "thickness_fft_um": d_fft_um,
        "thickness_hilbert_um": d_hilbert_um,
        "reference_index": nref,
    }


def robust_affine_fit(prediction: np.ndarray, x: np.ndarray, observed: np.ndarray):
    xs = (x - x.mean()) / (x.max() - x.min())
    design = np.column_stack([prediction, np.ones_like(x), xs])
    weights = np.ones_like(x)
    beta = np.zeros(3)
    for _ in range(6):
        weighted = np.sqrt(weights)
        beta, *_ = np.linalg.lstsq(design * weighted[:, None], observed * weighted, rcond=None)
        residual = observed - design @ beta
        scale = 1.4826 * np.median(np.abs(residual - np.median(residual))) + 1e-9
        u = np.abs(residual) / (1.5 * scale)
        weights = np.where(u <= 1.0, 1.0, 1.0 / u)
    fitted = design @ beta
    residual = observed - fitted
    penalty = 1e3 if beta[0] <= 0 else 0.0
    return fitted, residual, beta, float(np.mean(np.minimum(residual**2, (3 * scale) ** 2)) + penalty)


def predictions_for_candidate(sample: str, params: dict, data: dict, config: dict, multibeam: bool):
    output = {}
    for series_id, series in data.items():
        if series["sample"] != sample:
            continue
        v = series["wavenumber"]
        if sample == "SiC":
            c = config["sic"]
            n1 = sic_index(v, params["epi_plasma_cm1"], params["plasma_damping_cm1"],
                eps_inf=c["eps_inf"], to_cm1=c["to_cm1"], lo_cm1=c["lo_cm1"],
                gamma_to_cm1=c["gamma_to_cm1"], gamma_lo_cm1=c["gamma_lo_cm1"])
            n2 = sic_index(v, params["sub_plasma_cm1"], params["plasma_damping_cm1"],
                eps_inf=c["eps_inf"], to_cm1=c["to_cm1"], lo_cm1=c["lo_cm1"],
                gamma_to_cm1=c["gamma_to_cm1"], gamma_lo_cm1=c["gamma_lo_cm1"])
        else:
            n1 = np.full_like(v, config["si"]["refractive_index"], dtype=complex)
            n2 = np.ones_like(v, dtype=complex)
        output[series_id] = layer_reflectance(v, float(series["angle"]), params["thickness_um"], n1, n2, multibeam=multibeam)
    return output


def candidate_score(sample: str, params: dict, data: dict, config: dict, multibeam: bool, stride: int):
    predictions = predictions_for_candidate(sample, params, data, config, multibeam)
    total = 0.0
    count = 0
    lo, hi = config["fit_band_cm1"]
    for series_id, pred in predictions.items():
        series = data[series_id]
        mask = (series["wavenumber"] >= lo) & (series["wavenumber"] <= hi) & ~series["qc_first"]
        idx = np.flatnonzero(mask)[::stride]
        _, _, _, score = robust_affine_fit(pred[idx], series["wavenumber"][idx], series["reflectance"][idx])
        total += score * len(idx)
        count += len(idx)
    return total / count


def fit_sample(sample: str, data: dict, config: dict, phase: dict, multibeam: bool,
               rng: np.random.Generator, warm_start: dict | None = None):
    if sample == "SiC":
        c = config["sic"]
        initial = np.median([value["thickness_fft_um"] for key, value in phase.items() if key.startswith("SiC")])
        candidates = []
        for _ in range(config["random_candidates"]):
            candidates.append({
                "thickness_um": float(np.clip(rng.normal(initial, 0.8), *c["thickness_um_range"])),
                "epi_plasma_cm1": float(rng.uniform(*c["epi_plasma_cm1_range"])),
                "sub_plasma_cm1": float(rng.uniform(*c["sub_plasma_cm1_range"])),
                "plasma_damping_cm1": float(np.exp(rng.uniform(np.log(c["plasma_damping_cm1_range"][0]), np.log(c["plasma_damping_cm1_range"][1])))),
            })
        if warm_start is not None:
            candidates.append(dict(warm_start))
    else:
        lo, hi = config["si"]["thickness_um_range"]
        candidates = [{"thickness_um": float(d)} for d in np.linspace(lo, hi, 801)]

    stride = int(config["search_stride"])
    scored = [(candidate_score(sample, p, data, config, multibeam, stride), p) for p in candidates]
    scored.sort(key=lambda item: item[0])
    best = dict(scored[0][1])

    for _ in range(3 if sample == "SiC" else 1):
        d0 = best["thickness_um"]
        thickness_bounds = config["sic"]["thickness_um_range"] if sample == "SiC" else config["si"]["thickness_um_range"]
        dgrid = np.linspace(max(thickness_bounds[0], d0 - 0.25), min(thickness_bounds[1], d0 + 0.25), 501)
        dscored = []
        for d in dgrid:
            p = dict(best); p["thickness_um"] = float(d)
            dscored.append((candidate_score(sample, p, data, config, multibeam, stride), p))
        best = min(dscored, key=lambda item: item[0])[1]
        if sample == "SiC":
            for name in ("epi_plasma_cm1", "sub_plasma_cm1", "plasma_damping_cm1"):
                options = []
                bounds = c[f"{name}_range"]
                for factor in (0.65, 0.8, 0.92, 1.0, 1.1, 1.25, 1.5):
                    p = dict(best)
                    p[name] = float(np.clip(best[name] * factor, bounds[0], bounds[1]))
                    options.append((candidate_score(sample, p, data, config, multibeam, stride), p))
                best = min(options, key=lambda item: item[0])[1]

    predictions = predictions_for_candidate(sample, best, data, config, multibeam)
    lo, hi = config["fit_band_cm1"]
    full_rows = []
    rss = 0.0
    n = 0
    nuisance = {}
    for series_id, pred in predictions.items():
        series = data[series_id]
        mask = (series["wavenumber"] >= lo) & (series["wavenumber"] <= hi) & ~series["qc_first"]
        idx = np.flatnonzero(mask)
        fitted, residual, beta, _ = robust_affine_fit(pred[idx], series["wavenumber"][idx], series["reflectance"][idx])
        rss += float(np.sum(residual**2)); n += len(idx)
        nuisance[series_id] = {"scale": float(beta[0]), "offset": float(beta[1]), "linear_baseline": float(beta[2])}
        for pos, fit, res in zip(idx, fitted, residual):
            full_rows.append((series_id, float(series["wavenumber"][pos]), float(series["reflectance"][pos]), float(fit), float(res)))
    k = len(best) + 3 * len(predictions)
    bic = n * math.log(rss / n) + k * math.log(n)
    robust_loss = candidate_score(sample, best, data, config, multibeam, 1)
    ric = n * math.log(robust_loss) + k * math.log(n)
    return {
        "sample": sample,
        "model": "multibeam" if multibeam else "double_beam",
        "parameters": best,
        "nuisance": nuisance,
        "n": n,
        "rss": rss,
        "rmse": math.sqrt(rss / n),
        "descriptive_bic_from_rss": bic,
        "robust_loss": robust_loss,
        "ric": ric,
        "prediction_rows": full_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    data = load_spectra(args.data)
    rng = np.random.default_rng(config["seed"])
    phase = {series_id: phase_baseline(series, config) for series_id, series in data.items()}

    fits = []
    for sample in ("SiC", "Si"):
        double_fit = fit_sample(sample, data, config, phase, False, rng)
        fits.append(double_fit)
        fits.append(fit_sample(sample, data, config, phase, True, rng,
                               warm_start=double_fit["parameters"]))

    output = {
        "experiment_id": "EXP001",
        "seed": config["seed"],
        "fit_band_cm1": config["fit_band_cm1"],
        "phase_baseline": phase,
        "fits": [{k: v for k, v in fit.items() if k != "prediction_rows"} for fit in fits],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    with args.predictions.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["sample", "model", "series_id", "wavenumber_cm1", "observed_reflectance", "fitted_reflectance", "residual"])
        for fit in fits:
            for row in fit["prediction_rows"]:
                writer.writerow([fit["sample"], fit["model"], *row])
    print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
