$ErrorActionPreference = "Stop"

Write-Host ">>> Telegram Sentinel: быстрый запуск" -ForegroundColor Cyan

# Paths
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backend = Join-Path $root "backend"
$bot = Join-Path $root "telegram-bot"
$mini = Join-Path $root "mini-app"

# Create venv if missing
$venv = Join-Path $backend ".venv"
if (-not (Test-Path (Join-Path $venv "Scripts\Activate.ps1"))) {
    Write-Host "Создаю виртуальное окружение..." -ForegroundColor Yellow
    python -m venv $venv
}

# Install backend deps
Write-Host "Установка зависимостей backend..." -ForegroundColor Yellow
& "$venv\Scripts\python.exe" -m pip install -r (Join-Path $backend "requirements.txt") | Out-Null

# Install bot deps
Write-Host "Установка зависимостей бота..." -ForegroundColor Yellow
& "$venv\Scripts\python.exe" -m pip install python-telegram-bot==20.8 requests | Out-Null

# Start backend (порт 8020)
Write-Host "Стартуем FastAPI на :8020" -ForegroundColor Green
Start-Process -NoNewWindow -WorkingDirectory $backend "$venv\Scripts\python.exe" -ArgumentList "-m","uvicorn","main:app","--host","0.0.0.0","--port","8020","--reload"

# Start mini-app (static) на :5510
Write-Host "Стартуем mini-app (http.server) на :5510" -ForegroundColor Green
Start-Process -NoNewWindow -WorkingDirectory $mini "$venv\Scripts\python.exe" -ArgumentList "-m","http.server","5510"

# Start bot
Write-Host "Стартуем Telegram-бот" -ForegroundColor Green
Start-Process -NoNewWindow -WorkingDirectory $bot "$venv\Scripts\python.exe" -ArgumentList "bot.py"

Write-Host "`nГотово. Эндпоинты:" -ForegroundColor Cyan
Write-Host "API:       http://localhost:8000" -ForegroundColor Cyan
Write-Host "Mini App:  http://localhost:5500" -ForegroundColor Cyan
Write-Host "WebSocket: ws://localhost:8000/ws/alerts" -ForegroundColor Cyan
Write-Host "`nОстановить все процессы можно через диспетчер задач или вручную." -ForegroundColor Yellow

