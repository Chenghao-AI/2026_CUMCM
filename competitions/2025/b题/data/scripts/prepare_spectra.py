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
