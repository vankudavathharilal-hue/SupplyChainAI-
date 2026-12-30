param(
    [string]$Python = "",
    [switch]$NoTrain,
    [switch]$NoMLflow
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
# Avoid filling C: with bytecode, pip caches or large temporary files.
$runtime = Join-Path $PSScriptRoot ".runtime"
New-Item -ItemType Directory -Force $runtime | Out-Null
$env:TEMP = $runtime
$env:TMP = $runtime
$env:MPLCONFIGDIR = Join-Path $runtime "matplotlib"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PIP_NO_CACHE_DIR = "1"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"
$required = "import pandas, numpy, sklearn, joblib, streamlit, matplotlib"
$project1 = "$env:USERPROFILE\Downloads\BigMart_Complete\BigMart_Complete\.venv\Scripts\python.exe"
$project2 = "$env:USERPROFILE\Downloads\Customer_Churn_Complete\Customer_Churn_Complete\.venv\Scripts\python.exe"
$local = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$known = @($Python, $project1, $project2, $local)
if ($env:VIRTUAL_ENV) { $known += (Join-Path $env:VIRTUAL_ENV "Scripts\python.exe") }
$py = $null
foreach ($candidate in $known) {
    if ($candidate -and (Test-Path -LiteralPath $candidate)) {
        try {
            & $candidate -c $required 2>$null
            if ($LASTEXITCODE -eq 0) { $py = $candidate; break }
        } catch { continue }
    }
}
if (-not $py) {
    Write-Host "No complete existing environment found. Creating a project-local environment." -ForegroundColor Yellow
    $drive = (Get-Item $PSScriptRoot).PSDrive
    if ($drive.Free -lt 3GB) { throw "Extract the project on D: (at least 3 GB free) before installing." }
    $base = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
    if (-not (Test-Path $base)) { throw "Python 3.12 not found. Pass -Python path to a working ML environment." }
    & $base -m venv (Join-Path $PSScriptRoot ".venv")
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
    $py = $local
    & $py -m pip install --no-cache-dir -r requirements-dev.txt
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
}
Write-Host "Using existing Python: $py" -ForegroundColor Green
Set-Content -Path (Join-Path $runtime "python_path.txt") -Value $py -Encoding UTF8
& $py -c $required
if ($LASTEXITCODE -ne 0) { throw "Required dependencies are not installed." }
if (-not $NoTrain) {
    & $py -m src.eda
    if ($LASTEXITCODE -ne 0) { throw "EDA failed" }
    $argsTrain = @("-m","src.train","--sync-requirements")
    if (-not $NoMLflow) {
        try {
            & $py -c "import mlflow" 2>$null
            if ($LASTEXITCODE -eq 0) { $argsTrain += "--mlflow" }
            else { Write-Warning "MLflow missing; proceeding with local metrics and reports." }
        } catch { Write-Warning "MLflow missing; proceeding with local metrics and reports." }
    }
    & $py @argsTrain
    if ($LASTEXITCODE -ne 0) { throw "Training or MLflow logging failed. Inspect the error before restarting." }
}
& $py -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Automated tests failed. For a model version mismatch, run without -NoTrain." }
Write-Host "PIPELINE AND TESTS COMPLETE. Starting Streamlit on port 8504..." -ForegroundColor Green
& $py -m streamlit run app.py --server.port 8504
