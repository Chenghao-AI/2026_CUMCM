# 附录：支撑材料与完整源程序

## A. 支撑材料文件列表

| 路径 | 作用 | 关联结论 | SHA-256 |
|---|---|---|---|
| `data/scripts/prepare_spectra.py` | 原始附件规范化与质量标记 | C02;C10 | `d4e090555329d3d89d693f1ace00d70a9645d570745aa7eab490b75f0130a98e` |
| `models/src/optics.py` | Fresnel双光束与Airy及Si-Drude核心函数 | C01;C05;C06;C08;C13 | `b5c3b43ec86d57924fef10583ae7b6fbe62b97baba50fb3bd4b4e0b205b395d3` |
| `models/src/run_models.py` | 主模型拟合与频域基线 | C02;C03;C06;C09 | `fa2bec60a5e1914941366886bfac5e3eaba328f484978ec0e6a0a28635f56023` |
| `models/src/validate_models.py` | 验证矩阵与敏感性实验 | C04;C05;C08;C10;C11 | `761e111b56f5b7256162f3661b6407dbce856dd32e4d3f7dd0a33606992467b1` |
| `models/src/seed_robustness.py` | 随机种子稳健性 | C10 | `9baaeaeb884c284417329da7a4e74f5e10ec287767fd17df5d05ff95e320fd45` |
| `models/src/multibeam_diagnostics.py` | 高阶往返因子诊断 | C06;C07 | `837d58fc61e9e5b2c688011de81d7200d5210005bbfccf86b265db489c7913ce` |
| `models/src/partial_coherence.py` | 部分相干桥接模型 | C05;C08 | `c8690827a430e71c09952e53067f31a0a69a7ef7c691d12dad1b6fe3c4a69d0d` |
| `models/src/block_holdout.py` | 连续波段留出 | C05;C08;C09;C11 | `8d423b10327fdb589ad2ac623d9c6396eda466b8f791cdb2e6e6eef6332dbd0c` |
| `models/src/dynamic_extrema.py` | 动态折射率极值序列交叉估计 | C02;C03;C12 | `748f0321313723e8dd307f4eab5a2e8e4418b3fbb313fd1cef7172193a80b416` |
| `models/src/si_convergence_model.py` | 硅片收敛包络与多光束分层拟合 | C08;C09;C13 | `f897e571b458ad7ca4f7186b32130629596cf9ad7c79d0f3ea86677f0e3c1db1` |
| `models/configs/r3-default.json` | 固定模型参数边界与随机种子 | C02;C06;C09 | `4cb3d16aa30a92be75988d2ece85ab853b48a2b69978867ace4fdfdcc8ef48cb` |
| `models/requirements.txt` | 模型运行依赖 | all | `7e7b4c990605a5f7fe85702bf01bae0a62800c1b9b6b73c5a882fa4d1eab4f53` |
| `supporting/README.md` | 复现说明 | all | `c901313e3c566d8c5d6b19b99bb66fb53723ed2bd051f32655479d11b8de9d7c` |
| `supporting/requirements.txt` | 复现环境依赖 | all | `60c1140f0b6c4d98f154f23d7ecdad7c76cbb96aaee353f2f549049540fcaffd` |
| `supporting/reproduce.ps1` | 一键复现实验入口 | all | `902b70451af4e71835e58f921b6ba1ca7d1486ecf50f93c48d566116cc12768c` |
| `experiments/experiment-registry.csv` | 实验命令与状态登记 | all | `272a1cbe796fb245a2fd62de172aa7028a0f3e984f62eab6816f2d9279d32d49` |
| `experiments/results/EXP001-model-results.json` | 主模型数值结果 | C02;C06;C09 | `c9d29ab4bad0ee60b9ed8c014fda467e47886d63d196f9deae9512031ea8bca4` |
| `experiments/results/EXP001-fit-curves.csv` | 主模型拟合曲线 | C02;C06;C09 | `78687af9875ae683ba4c40a3cac1d3c4905846119709819c239fca187bca1e1b` |
| `experiments/results/EXP002-validation-results.json` | 综合验证结果 | C04;C05;C08;C10;C11 | `c796a0629b25c4ed33333cc265ba1184da39731ccd0b8c7ad5092262db443b4f` |
| `experiments/results/EXP002-sensitivity-table.csv` | 敏感性明细表 | C04;C10 | `2dcd5216429127e0b85c407d402ba34e4ba4515ad6be10436e95341c0be9447f` |
| `experiments/results/EXP003-seed-robustness.json` | 随机种子结果 | C10 | `23b10395b438a30c8a8769260246af6cbded3d7cbd62050d40390dd6ac2da313` |
| `experiments/results/EXP004-multibeam-diagnostics.json` | 多光束量级诊断 | C06;C07 | `681684903749f0a9d1b2d4e049b33a68d826a2183d7a103f442240e931314554` |
| `experiments/results/EXP005-partial-coherence.json` | 部分相干结果 | C05;C08 | `8a7c8a075b6a95987c9d1a750e24df0ccb4be97c52aa83be72f188b156405001` |
| `experiments/results/EXP006-block-holdout.json` | 连续波段留出结果 | C05;C08;C09;C11 | `7b392d9d84f32912859d63d507af82b01de62ec3d1dbf581e3121de2e0bc8b5c` |
| `experiments/results/EXP007-dynamic-extrema.json` | 动态极值序列结果 | C02;C03;C12 | `784385c2f5ae3e4dfd160747fd52b2ed44d77293fe012d9eedb985852036fb43` |
| `experiments/results/EXP008-si-convergence.json` | 硅片动态Drude-Airy拟合与验证 | C08;C09;C13 | `57fb548d166e602392416385e12ecc20bb92f0c5f698ff1e53398c242f3f47e8` |
| `experiments/results/EXP008-si-convergence-predictions.csv` | 硅片观测与三模型拟合曲线 | C08;C09;C13 | `b5385b76e974d655251da51f72ce7f7244c8752ab4b8dbd484839b6f8c4cd896` |
| `analysis/structural-diagnostics.md` | 全域结构特征与损失函数压力测试 | C08;C09;C13 | `da7b744e24f684aa9837403d2b6ee5146e81b8bed6aa7cd4e60e4d989fac2c9a` |
| `paper/claim-evidence-matrix.csv` | 论文主张与证据映射 | all | `6f57f7109a58989ca80d4ca7bc5a780237b2ce2fe830ba47f03334eab15e3551` |
| `sources/source-registry.csv` | 文献来源登记 | all | `18b37110df25798cc64a504cf745b1560bfb0cdf089d75d0071d45bf73e95729` |

## B. 完整、可运行的源程序代码

以下代码与支撑材料中的源文件逐字节对应；二进制数据和大篇幅中间结果仅列在文件清单中。

### B.1 `data/scripts/prepare_spectra.py`

SHA-256: `d4e090555329d3d89d693f1ace00d70a9645d570745aa7eab490b75f0130a98e`

```python
#!/usr/bin/env python3
"""Create a traceable long-form copy of the four FTIR spectra.

Raw workbooks are never modified. Suspect values are retained and flagged so
modeling code can perform explicit, registered sensitivity analyses.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from openpyxl import load_workbook


PROJECT = Path(__file__).resolve().parents[2]
INPUT_DIR = PROJECT / "input" / "附件"
OUTPUT_DIR = PROJECT / "data" / "processed"
OUTPUT_CSV = OUTPUT_DIR / "spectra-long.csv"
OUTPUT_MANIFEST = OUTPUT_DIR / "processed-manifest.json"

SOURCES = [
    ("附件1.xlsx", "SiC", 10),
    ("附件2.xlsx", "SiC", 15),
    ("附件3.xlsx", "Si", 10),
    ("附件4.xlsx", "Si", 15),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    source_records: list[dict[str, object]] = []
    reference_grid: list[float] | None = None

    for filename, sample, angle in SOURCES:
        path = INPUT_DIR / filename
        workbook = load_workbook(path, read_only=True, data_only=True)
        worksheet = workbook.active
        header = [worksheet.cell(1, 1).value, worksheet.cell(1, 2).value]
        if header != ["波数 (cm-1)", "反射率 (%)"]:
            raise ValueError(f"unexpected header in {filename}: {header!r}")

        grid: list[float] = []
        source_stats = {
            "source_file": filename,
            "sample": sample,
            "incidence_deg": angle,
            "row_count": 0,
            "first_point_zero_count": 0,
            "outside_0_100_count": 0,
        }
        for observation_index, (wavenumber, reflectance) in enumerate(
            worksheet.iter_rows(min_row=2, max_col=2, values_only=True), start=1
        ):
            if not isinstance(wavenumber, (int, float)) or not isinstance(reflectance, (int, float)):
                raise ValueError(f"non-numeric observation in {filename} row {observation_index + 1}")
            wavenumber = float(wavenumber)
            reflectance = float(reflectance)
            grid.append(wavenumber)

            first_zero = observation_index == 1 and reflectance == 0.0
            outside = reflectance < 0.0 or reflectance > 100.0
            source_stats["row_count"] += 1
            source_stats["first_point_zero_count"] += int(first_zero)
            source_stats["outside_0_100_count"] += int(outside)
            rows.append(
                {
                    "series_id": f"{sample}_{angle}deg",
                    "sample": sample,
                    "incidence_deg": angle,
                    "source_file": filename,
                    "source_excel_row": observation_index + 1,
                    "wavenumber_cm1": format(wavenumber, ".10g"),
                    "reflectance_pct": format(reflectance, ".12g"),
                    "qc_first_point_zero": int(first_zero),
                    "qc_reflectance_outside_0_100": int(outside),
                    "qc_any": int(first_zero or outside),
                }
            )
        workbook.close()

        if any(b <= a for a, b in zip(grid, grid[1:])):
            raise ValueError(f"wavenumber grid is not strictly increasing in {filename}")
        if reference_grid is None:
            reference_grid = grid
        elif grid != reference_grid:
            raise ValueError(f"wavenumber grid differs in {filename}")

        source_stats["sha256"] = sha256(path)
        source_stats["wavenumber_min_cm1"] = min(grid)
        source_stats["wavenumber_max_cm1"] = max(grid)
        source_records.append(source_stats)

    fieldnames = list(rows[0])
    with OUTPUT_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    assert reference_grid is not None
    steps = [b - a for a, b in zip(reference_grid, reference_grid[1:])]
    ordered_steps = sorted(steps)
    manifest = {
        "schema_version": 1,
        "transformation": {
            "script": "data/scripts/prepare_spectra.py",
            "operation": "lossless long-form copy with additive QC flags",
            "raw_values_changed": False,
            "rows_removed": 0,
            "reversible": True,
        },
        "inputs": source_records,
        "output": {
            "path": "data/processed/spectra-long.csv",
            "sha256": sha256(OUTPUT_CSV),
            "row_count": len(rows),
            "series_count": len(SOURCES),
            "wavenumber_grid_equal": True,
            "wavenumber_step_median_cm1": ordered_steps[len(ordered_steps) // 2],
            "qc_any_count": sum(int(row["qc_any"]) for row in rows),
        },
    }
    OUTPUT_MANIFEST.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest["output"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### B.2 `models/src/optics.py`

SHA-256: `b5c3b43ec86d57924fef10583ae7b6fbe62b97baba50fb3bd4b4e0b205b395d3`

```python
from __future__ import annotations

import numpy as np


def sic_index(
    wavenumber_cm1: np.ndarray,
    plasma_cm1: float,
    plasma_damping_cm1: float,
    *,
    eps_inf: float,
    to_cm1: float,
    lo_cm1: float,
    gamma_to_cm1: float,
    gamma_lo_cm1: float,
) -> np.ndarray:
    v = np.asarray(wavenumber_cm1, dtype=float)
    phonon = eps_inf * (
        (lo_cm1**2 - v**2 - 1j * gamma_lo_cm1 * v)
        / (to_cm1**2 - v**2 - 1j * gamma_to_cm1 * v)
    )
    drude = plasma_cm1**2 / (v**2 + 1j * plasma_damping_cm1 * v)
    n = np.sqrt(phonon - drude + 0j)
    return np.where(np.imag(n) < 0, -n, n)


def si_drude_index(
    wavenumber_cm1: np.ndarray,
    plasma_cm1: float,
    damping_cm1: float,
    *,
    eps_inf: float = 11.704,
) -> np.ndarray:
    """Complex refractive index of doped silicon in wavenumber units.

    The fitted plasma and damping wavenumbers are effective optical
    parameters.  Carrier density conversion therefore requires an explicit
    effective-mass assumption and is reported separately from the fit.
    """
    v = np.asarray(wavenumber_cm1, dtype=float)
    dielectric = eps_inf - plasma_cm1**2 / (v**2 + 1j * damping_cm1 * v)
    n = np.sqrt(dielectric + 0j)
    return np.where(np.imag(n) < 0, -n, n)


def _cosine_in_medium(n0: complex, sin_theta0: float, n: np.ndarray) -> np.ndarray:
    value = np.sqrt(1.0 - (n0 * sin_theta0 / n) ** 2 + 0j)
    return np.where(np.real(value) < 0, -value, value)


def _interface_coefficients(
    ni: np.ndarray,
    ci: np.ndarray,
    nj: np.ndarray,
    cj: np.ndarray,
    polarization: str,
) -> np.ndarray:
    if polarization == "s":
        return (ni * ci - nj * cj) / (ni * ci + nj * cj)
    if polarization == "p":
        return (nj * ci - ni * cj) / (nj * ci + ni * cj)
    raise ValueError(polarization)


def _interface_transmission(
    ni: np.ndarray,
    ci: np.ndarray,
    nj: np.ndarray,
    cj: np.ndarray,
    polarization: str,
) -> np.ndarray:
    if polarization == "s":
        return 2.0 * ni * ci / (ni * ci + nj * cj)
    if polarization == "p":
        return 2.0 * ni * ci / (nj * ci + ni * cj)
    raise ValueError(polarization)


def layer_reflectance(
    wavenumber_cm1: np.ndarray,
    incidence_deg: float,
    thickness_um: float,
    n_layer: np.ndarray,
    n_substrate: np.ndarray,
    *,
    multibeam: bool,
) -> np.ndarray:
    v = np.asarray(wavenumber_cm1, dtype=float)
    n0 = np.ones_like(v, dtype=complex)
    theta0 = np.deg2rad(incidence_deg)
    c0 = np.full_like(v, np.cos(theta0), dtype=complex)
    s0 = float(np.sin(theta0))
    c1 = _cosine_in_medium(1.0 + 0j, s0, n_layer)
    c2 = _cosine_in_medium(1.0 + 0j, s0, n_substrate)
    beta = 2.0 * np.pi * v * (thickness_um * 1e-4) * n_layer * c1
    propagation = np.exp(2j * beta)

    reflectances = []
    for pol in ("s", "p"):
        r01 = _interface_coefficients(n0, c0, n_layer, c1, pol)
        r12 = _interface_coefficients(n_layer, c1, n_substrate, c2, pol)
        if multibeam:
            amplitude = (r01 + r12 * propagation) / (1.0 + r01 * r12 * propagation)
        else:
            t01 = _interface_transmission(n0, c0, n_layer, c1, pol)
            t10 = _interface_transmission(n_layer, c1, n0, c0, pol)
            amplitude = r01 + t01 * t10 * r12 * propagation
        reflectances.append(np.abs(amplitude) ** 2)
    return np.real(0.5 * (reflectances[0] + reflectances[1]))
```

### B.3 `models/src/run_models.py`

SHA-256: `fa2bec60a5e1914941366886bfac5e3eaba328f484978ec0e6a0a28635f56023`

```python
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
```

### B.4 `models/src/validate_models.py`

SHA-256: `761e111b56f5b7256162f3661b6407dbce856dd32e4d3f7dd0a33606992467b1`

```python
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
```

### B.5 `models/src/seed_robustness.py`

SHA-256: `9baaeaeb884c284417329da7a4e74f5e10ec287767fd17df5d05ff95e320fd45`

```python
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
```

### B.6 `models/src/multibeam_diagnostics.py`

SHA-256: `837d58fc61e9e5b2c688011de81d7200d5210005bbfccf86b265db489c7913ce`

```python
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
```

### B.7 `models/src/partial_coherence.py`

SHA-256: `c8690827a430e71c09952e53067f31a0a69a7ef7c691d12dad1b6fe3c4a69d0d`

```python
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
```

### B.8 `models/src/block_holdout.py`

SHA-256: `8d423b10327fdb589ad2ac623d9c6396eda466b8f791cdb2e6e6eef6332dbd0c`

```python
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
```

### B.9 `models/src/dynamic_extrema.py`

SHA-256: `748f0321313723e8dd307f4eab5a2e8e4418b3fbb313fd1cef7172193a80b416`

```python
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
```

### B.10 `models/src/si_convergence_model.py`

SHA-256: `f897e571b458ad7ca4f7186b32130629596cf9ad7c79d0f3ea86677f0e3c1db1`

```python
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
```

### B.11 `supporting/reproduce.ps1`

SHA-256: `902b70451af4e71835e58f921b6ba1ca7d1486ecf50f93c48d566116cc12768c`

```powershell
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $PythonExe)) { $PythonExe = 'python' }
Push-Location $ProjectRoot
try {
    & $PythonExe data/scripts/prepare_spectra.py
    & $PythonExe models/src/run_models.py --config models/configs/r3-default.json --data data/processed/spectra-long.csv --output experiments/results/EXP001-model-results.json --predictions experiments/results/EXP001-fit-curves.csv
    & $PythonExe models/src/validate_models.py --config models/configs/r3-default.json --data data/processed/spectra-long.csv --model-results experiments/results/EXP001-model-results.json --predictions experiments/results/EXP001-fit-curves.csv --output experiments/results/EXP002-validation-results.json --table experiments/results/EXP002-sensitivity-table.csv
    & $PythonExe models/src/seed_robustness.py --config models/configs/r3-default.json --data data/processed/spectra-long.csv --output experiments/results/EXP003-seed-robustness.json
    & $PythonExe models/src/multibeam_diagnostics.py --config models/configs/r3-default.json --model-results experiments/results/EXP001-model-results.json --output experiments/results/EXP004-multibeam-diagnostics.json
    & $PythonExe models/src/partial_coherence.py --config models/configs/r3-default.json --data data/processed/spectra-long.csv --model-results experiments/results/EXP001-model-results.json --output experiments/results/EXP005-partial-coherence.json
    & $PythonExe models/src/block_holdout.py --config models/configs/r3-default.json --data data/processed/spectra-long.csv --model-results experiments/results/EXP001-model-results.json --output experiments/results/EXP006-block-holdout.json
    & $PythonExe models/src/dynamic_extrema.py --config models/configs/r3-default.json --data data/processed/spectra-long.csv --model-results experiments/results/EXP001-model-results.json --output experiments/results/EXP007-dynamic-extrema.json
    & $PythonExe models/src/si_convergence_model.py --data data/processed/spectra-long.csv --output experiments/results/EXP008-si-convergence.json --predictions experiments/results/EXP008-si-convergence-predictions.csv --seed 20250903
}
finally { Pop-Location }
```
