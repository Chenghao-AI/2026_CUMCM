[CmdletBinding()]
param(
    [string]$EnvironmentName = "mmw-compute",
    [switch]$WithTorch
)

$ErrorActionPreference = "Stop"
$conda = (Get-Command conda -ErrorAction SilentlyContinue).Source
if (-not $conda) {
    $fallback = Join-Path $env:USERPROFILE "miniconda3\Scripts\conda.exe"
    if (Test-Path -LiteralPath $fallback) { $conda = $fallback }
}
if (-not $conda) { throw "Conda was not found. Install Miniconda or provide it on PATH." }

& $conda create -n $EnvironmentName -y -c conda-forge python=3.12 pip numpy scipy pandas scikit-learn numba psutil joblib optuna pymoo
if ($LASTEXITCODE -ne 0) { throw "Conda environment creation failed." }

$python = (& $conda run -n $EnvironmentName python -c "import sys; print(sys.executable)").Trim().Split([Environment]::NewLine)[-1]
& $conda install -n $EnvironmentName -y -c conda-forge cupy
if ($LASTEXITCODE -ne 0) { throw "CuPy CUDA installation failed." }
if ($WithTorch) {
    & $python -m pip install --upgrade torch
    if ($LASTEXITCODE -ne 0) { throw "CUDA-enabled PyTorch installation failed." }
}

$configDirectory = Join-Path $env:USERPROFILE ".codex\math-modeling-workbench"
New-Item -ItemType Directory -Force -Path $configDirectory | Out-Null
$configPath = Join-Path $configDirectory "compute-env.json"
$payload = [ordered]@{
    schema_version = 1
    environment = $EnvironmentName
    python = $python
    created_at = [DateTime]::UtcNow.ToString("o")
    cupy_required = $true
    torch_requested = [bool]$WithTorch
}
$payload | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath $configPath

& $conda run -n $EnvironmentName python -c "import cupy as cp; x=cp.arange(1000000,dtype=cp.float32); print({'device': cp.cuda.runtime.getDeviceProperties(0)['name'].decode(), 'sum': float(x.sum().get())})"
if ($LASTEXITCODE -ne 0) { throw "CuPy was installed but the CUDA smoke test failed." }
Write-Output $configPath
