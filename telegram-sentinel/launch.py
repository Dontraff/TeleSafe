#!/usr/bin/env python3
"""
Простой и надежный запуск Telegram Sentinel
Автоматически создает venv, устанавливает зависимости и запускает все сервисы
"""
import os
import sys
import subprocess
import time
from pathlib import Path

# Цвета для вывода
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
BLUE = "\033[34m"
RESET = "\033[0m"

def print_status(msg, color=GREEN):
    print(f"{color}{msg}{RESET}")

def print_error(msg):
    print(f"{RED}❌ {msg}{RESET}")

def print_info(msg):
    print(f"{BLUE}ℹ️  {msg}{RESET}")

def check_python():
    """Проверка версии Python"""
    if sys.version_info < (3, 8):
        print_error("Требуется Python 3.8 или выше")
        sys.exit(1)
    print_status(f"✓ Python {sys.version.split()[0]}")

def setup_venv():
    """Создание и настройка виртуального окружения"""
    root = Path(__file__).parent
    venv_path = root / ".venv"
    venv_python = venv_path / "Scripts" / "python.exe"
    
    # Создаем venv если нет
    if not venv_path.exists():
        print_info("Создаю виртуальное окружение...")
        subprocess.run([sys.executable, "-m", "venv", str(venv_path)], check=True)
        print_status("✓ Виртуальное окружение создано")
    else:
        print_status("✓ Виртуальное окружение найдено")
    
    # Проверяем наличие pip
    if not (venv_path / "Scripts" / "pip.exe").exists():
        print_info("Устанавливаю pip...")
        subprocess.run([str(venv_python), "-m", "ensurepip", "--upgrade"], check=True)
    
    return venv_python

def install_dependencies(venv_python):
    """Установка зависимостей"""
    root = Path(__file__).parent
    requirements = root / "requirements.txt"
    
    if not requirements.exists():
        print_error(f"Файл {requirements} не найден!")
        sys.exit(1)
    
    print_info("Устанавливаю зависимости...")
    try:
        subprocess.run(
            [str(venv_python), "-m", "pip", "install", "--upgrade", "pip"],
            check=True,
            capture_output=True
        )
        subprocess.run(
            [str(venv_python), "-m", "pip", "install", "-r", str(requirements)],
            check=True,
            capture_output=True
        )
        print_status("✓ Зависимости установлены")
    except subprocess.CalledProcessError as e:
        print_error(f"Ошибка установки зависимостей: {e}")
        sys.exit(1)

def check_config():
    """Проверка конфигурации"""
    root = Path(__file__).parent
    bot_config = root / "telegram-bot" / "config.py"
    
    if not bot_config.exists():
        print_error(f"Файл конфигурации бота не найден: {bot_config}")
        return False
    
    # Простая проверка токена
    try:
        with open(bot_config, "r", encoding="utf-8") as f:
            content = f.read()
            if "YOUR_BOT_TOKEN" in content or "BOT_TOKEN = \"\"" in content:
                print_error("⚠️  Не настроен BOT_TOKEN в telegram-bot/config.py")
                return False
    except Exception:
        pass
    
    return True

def main():
    """Главная функция запуска"""
    print_status("=" * 60)
    print_status("🚀 Telegram Sentinel - Запуск системы")
    print_status("=" * 60)
    
    # Проверки
    check_python()
    
    # Настройка venv
    venv_python = setup_venv()
    
    # Установка зависимостей
    install_dependencies(venv_python)
    
    # Проверка конфигурации
    if not check_config():
        print_info("Продолжаю запуск, но бот может не работать...")
    
    # Запуск основного сервера
    root = Path(__file__).parent
    main_py = root / "main.py"
    
    if not main_py.exists():
        print_error(f"Файл {main_py} не найден!")
        sys.exit(1)
    
    print_status("=" * 60)
    print_status("✅ Все готово! Запускаю сервер...")
    print_status("=" * 60)
    print_info("API: http://localhost:8020")
    print_info("Мини-приложение: http://localhost:8020")
    print_info("Для остановки нажмите Ctrl+C")
    print_status("=" * 60)
    
    # Запуск
    try:
        os.chdir(root)
        subprocess.run([str(venv_python), str(main_py)], check=True)
    except KeyboardInterrupt:
        print_status("\n✓ Сервер остановлен")
    except subprocess.CalledProcessError as e:
        print_error(f"Ошибка запуска: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

