from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from run_models import fit_sample, load_spectra, phase_baseline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    data = load_spectra(args.data)
    phase = {series_id: phase_baseline(series, config) for series_id, series in data.items()}
    seeds = [20250902, 20250903, 20250904]
    runs = []
    for seed in seeds:
        fit = fit_sample("SiC", data, config, phase, False, np.random.default_rng(seed))
        runs.append({
            "seed": seed,
            "thickness_um": fit["parameters"]["thickness_um"],
            "parameters": fit["parameters"],
            "rmse": fit["rmse"],
            "ric": fit["ric"],
        })
    thickness = np.asarray([run["thickness_um"] for run in runs])
    result = {
        "experiment_id": "EXP003",
        "algorithm": "full_SiC_double_beam_fit",
        "random_candidates_per_seed": config["random_candidates"],
        "runs": runs,
        "summary": {
            "mean_um": float(thickness.mean()),
            "sample_sd_um": float(thickness.std(ddof=1)),
            "range_um": [float(thickness.min()), float(thickness.max())],
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
