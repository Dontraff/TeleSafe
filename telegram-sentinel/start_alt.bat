@echo off
REM Альтернативный запуск - использует py напрямую
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo 🚀 Telegram Sentinel - Запуск через py
echo ============================================================
echo.

py launch.py

if errorlevel 1 (
    echo.
    echo ❌ Ошибка! Попробуйте: python launch.py
    pause
    exit /b 1
)

pause

