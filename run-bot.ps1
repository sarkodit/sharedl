$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
    .\.venv\Scripts\pip.exe install -r requirements.txt
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "File .env baru dibuat. Buka .env dan isi TELEGRAM_BOT_TOKEN dari @BotFather, lalu jalankan lagi." -ForegroundColor Yellow
    exit 1
}

Write-Host "Starting ShareDL Telegram Bot..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m app.telegram_bot
