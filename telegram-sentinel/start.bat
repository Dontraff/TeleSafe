@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo 🚀 Telegram Sentinel - Быстрый запуск
echo ============================================================
echo.

REM Проверка Python (пробуем разные варианты)
set PYTHON_CMD=

REM Пробуем py (Python Launcher для Windows - самый надежный)
py --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=py
    goto :found
)

REM Пробуем python
python --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=python
    goto :found
)

REM Пробуем python3
python3 --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=python3
    goto :found
)

REM Python не найден
echo ❌ Python не найден! Установите Python 3.8+
echo.
echo Попробуйте:
echo   1. Установить Python с https://www.python.org/
echo   2. При установке отметить "Add Python to PATH"
echo   3. Или запустить напрямую: py launch.py
echo   4. Или: python launch.py
echo.
pause
exit /b 1

:found
echo ✓ Python найден: %PYTHON_CMD%
%PYTHON_CMD% --version
echo.

REM Запуск через launch.py
echo Запуск launch.py...
echo.
%PYTHON_CMD% launch.py

if errorlevel 1 (
    echo.
    echo ❌ Ошибка запуска!
    echo.
    echo Попробуйте запустить напрямую:
    echo   %PYTHON_CMD% launch.py
    echo.
    pause
    exit /b 1
)

pause
