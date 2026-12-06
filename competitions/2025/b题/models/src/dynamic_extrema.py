from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from optics import sic_index


def moving_average(values: np.ndarray, window: int) -> np.ndarray:
    kernel = np.ones(window, dtype=float) / window
    padded = np.pad(values, (window // 2, window // 2), mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def select_minima(wavenumber: np.ndarray, reflectance: np.ndarray, window: int,
                  minimum_separation_cm1: float = 160.0) -> np.ndarray:
    smooth = moving_average(reflectance, window)
    candidates = np.where((smooth[1:-1] < smooth[:-2]) & (smooth[1:-1] <= smooth[2:]))[0] + 1
    candidates = candidates[(wavenumber[candidates] >= wavenumber[0] + 80.0) &
                            (wavenumber[candidates] <= wavenumber[-1] - 20.0)]
    selected: list[int] = []
    for index in candidates[np.argsort(smooth[candidates])]:
        if all(abs(wavenumber[index] - wavenumber[other]) >= minimum_separation_cm1 for other in selected):
            selected.append(int(index))
    return np.asarray(sorted(selected), dtype=int)


def theil_sen_slope(values: np.ndarray) -> float:
    slopes = [(values[j] - values[i]) / (j - i)
              for i in range(len(values)) for j in range(i + 1, len(values))]
    return float(np.median(slopes))


def estimate(wavenumber: np.ndarray, reflectance: np.ndarray, angle_deg: float,
             window: int, plasma_cm1: float, damping_cm1: float, optical: dict) -> dict:
    indices = select_minima(wavenumber, reflectance, window)
    minima = wavenumber[indices]
    refractive = np.real(sic_index(minima, plasma_cm1, damping_cm1, **optical))
    q = np.sqrt(refractive ** 2 - np.sin(np.deg2rad(angle_deg)) ** 2)
    phase_coordinate = minima * q
    slope = theil_sen_slope(phase_coordinate)
    return {
        "window_points": window,
        "minimum_count": int(len(minima)),
        "minima_cm1": minima.tolist(),
        "thickness_um": 1e4 / (2.0 * slope),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--model-results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    data = pd.read_csv(args.data)
    model_results = json.loads(args.model_results.read_text(encoding="utf-8"))
    parameters = next(item["parameters"] for item in model_results["fits"]
                      if item["sample"] == "SiC" and item["model"] == "double_beam")
    base_optical = {key: value for key, value in config["sic"].items() if not key.endswith("_range")}
    scenarios = {
        "fitted_anchor": (parameters["epi_plasma_cm1"], base_optical["eps_inf"]),
        "zero_plasma": (0.0, base_optical["eps_inf"]),
        "upper_plasma": (config["sic"]["epi_plasma_cm1_range"][1], base_optical["eps_inf"]),
        "eps_inf_x0.98": (parameters["epi_plasma_cm1"], base_optical["eps_inf"] * 0.98),
        "eps_inf_x1.02": (parameters["epi_plasma_cm1"], base_optical["eps_inf"] * 1.02),
    }
    results = []
    for series_id, angle in (("SiC_10deg", 10.0), ("SiC_15deg", 15.0)):
        frame = data[(data["series_id"] == series_id) &
                     (data["wavenumber_cm1"] >= config["fit_band_cm1"][0]) &
                     (data["wavenumber_cm1"] <= config["fit_band_cm1"][1])]
        x = frame["wavenumber_cm1"].to_numpy(float)
        y = frame["reflectance_pct"].to_numpy(float)
        for scenario, (plasma, eps_inf) in scenarios.items():
            optical = dict(base_optical)
            optical["eps_inf"] = eps_inf
            for window in (61, 101, 151):
                item = estimate(x, y, angle, window, plasma, parameters["plasma_damping_cm1"], optical)
                item.update({"series_id": series_id, "angle_deg": angle, "scenario": scenario,
                             "plasma_cm1": plasma, "eps_inf": eps_inf})
                results.append(item)
    central = [item["thickness_um"] for item in results if item["scenario"] == "fitted_anchor"]
    optical_sensitivity = [item["thickness_um"] for item in results]
    output = {
        "experiment_id": "EXP007",
        "method": "dynamic refractive-index minima sequence with Theil-Sen order regression",
        "fit_band_cm1": config["fit_band_cm1"],
        "results": results,
        "summary": {
            "central_median_um": float(np.median(central)),
            "central_range_um": [float(np.min(central)), float(np.max(central))],
            "all_optical_scenarios_range_um": [float(np.min(optical_sensitivity)), float(np.max(optical_sensitivity))],
            "full_spectrum_m1_um": parameters["thickness_um"],
            "difference_central_minus_m1_um": float(np.median(central) - parameters["thickness_um"]),
        },
        "limitations": [
            "Peak locations are independent of amplitude fitting, but refractive-index anchors overlap with EXP001.",
            "Window and optical scenarios are treated as a robustness grid, not repeated random samples.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(output["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

