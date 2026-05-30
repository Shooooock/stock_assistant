$token = Read-Host "Paste your Tushare token"

if ([string]::IsNullOrWhiteSpace($token)) {
    Write-Error "Token is empty. Nothing was written."
    exit 1
}

$envPath = Join-Path (Split-Path $PSScriptRoot -Parent) ".env"
"TUSHARE_TOKEN=$token" | Set-Content -Path $envPath -Encoding UTF8
Write-Host "Wrote TUSHARE_TOKEN to $envPath"
