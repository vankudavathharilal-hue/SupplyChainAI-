param([string]$Python = "", [int]$Port = 8504)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$runtime = Join-Path $PSScriptRoot ".runtime"
New-Item -ItemType Directory -Force $runtime | Out-Null
$env:TEMP = $runtime
$env:TMP = $runtime
$env:PIP_NO_CACHE_DIR = "1"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = "false"
$base = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$local = Join-Path $PSScriptRoot ".venv-app\Scripts\python.exe"
$check = "import sys,json,importlib.metadata as m; v=json.load(open('models/versions.json')); assert sys.version_info[:2]==(3,12), 'Python 3.12 required'; assert all(m.version(k)==v[k] for k in ('scikit-learn','pandas','numpy','joblib')), 'Model version mismatch'; import streamlit,sklearn,pandas,numpy,joblib; from packaging.version import Version; assert Version(streamlit.__version__)>=Version('1.50'), 'Streamlit 1.50+ required'"
$candidates = @($Python, $local, (Join-Path $PSScriptRoot ".venv\Scripts\python.exe"))
if ($env:VIRTUAL_ENV) {$candidates += Join-Path $env:VIRTUAL_ENV "Scripts\python.exe"}
$candidates += @(
    "$env:USERPROFILE\Downloads\BigMart_Complete\BigMart_Complete\.venv\Scripts\python.exe",
    "$env:USERPROFILE\Downloads\Customer_Churn_Complete\Customer_Churn_Complete\.venv\Scripts\python.exe",
    "D:\ChuurnAI-Customer-Retention-Intelligence\.venv\Scripts\python.exe",
    "D:\MedEntityAI_Complete\.venv\Scripts\python.exe",
    $base
)
$systemPython=Get-Command python -ErrorAction SilentlyContinue
if ($systemPython) {$candidates += $systemPython.Source}
$py=$null
foreach($candidate in $candidates) {
    if ($candidate -and (Test-Path -LiteralPath $candidate)) {
        try {
            & $candidate -c $check 2>$null
            if ($LASTEXITCODE -eq 0) {$py=(Resolve-Path -LiteralPath $candidate).Path; break}
        } catch {continue}
    }
}
if (-not $py) {
    $drive=(Get-Item $PSScriptRoot).PSDrive
    if ($drive -and $drive.Free -lt 2GB) {throw "Not enough space. Extract this project onto D: with at least 2 GB free."}
    $seed=$null
    foreach ($candidate in @($Python,$base,($systemPython | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue))) {
        if ($candidate -and (Test-Path -LiteralPath $candidate)) {
            try {
                & $candidate -c "import sys; assert sys.version_info[:2]==(3,12)" 2>$null
                if ($LASTEXITCODE -eq 0) {$seed=$candidate;break}
            } catch {continue}
        }
    }
    if (-not $seed) {throw "Python 3.12 not found. Use -Python followed by the path to your Python 3.12 executable."}
    Write-Host "Creating a project-local app environment. No MLflow/Jupyter installation needed." -ForegroundColor Cyan
    if (-not (Test-Path -LiteralPath $local)) {
        & $seed -m venv (Join-Path $PSScriptRoot ".venv-app")
        if ($LASTEXITCODE -ne 0) {throw "Environment creation failed."}
    }
    & $local -m pip install --no-cache-dir -r requirements.txt
    if ($LASTEXITCODE -ne 0) {throw "Installation failed. Check the connection and drive space."}
    & $local -c $check
    if ($LASTEXITCODE -ne 0) {throw "Installed dependencies did not match the model."}
    $py=$local
}
Write-Host "Using Python: $py" -ForegroundColor Green
Set-Content -Path (Join-Path $runtime "python_path.txt") -Value $py -Encoding UTF8
& $py -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) {throw "Model verification failed."}
Write-Host "MODEL AND APP CHECKS PASSED. Open http://localhost:$Port" -ForegroundColor Green
& $py -m streamlit run app.py --server.port $Port
if ($LASTEXITCODE -ne 0) {throw "Streamlit failed to launch."}
