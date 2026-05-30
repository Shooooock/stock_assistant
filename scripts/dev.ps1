$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent
$python = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Error "Python virtual environment not found at $python"
    exit 1
}

Start-Process -WindowStyle Hidden -WorkingDirectory $root -FilePath $python -ArgumentList @(
    "-m", "uvicorn", "app.main:app", "--port", "8020"
)

$frontend = Join-Path $root "frontend"
$vite = Join-Path $frontend "node_modules\vite\bin\vite.js"
Start-Process -WindowStyle Hidden -WorkingDirectory $frontend -FilePath "node" -ArgumentList @($vite, "--port", "5173", "--host", "127.0.0.1", "--force")

Write-Host "Backend:  http://localhost:8020"
Write-Host "Frontend: http://localhost:5173"
