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
