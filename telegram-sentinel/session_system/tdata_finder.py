"""
Поиск папки tdata Telegram Desktop на компьютере
"""
import os
from pathlib import Path
from .platform_detector import detect_platform


def find_tdata():
    """
    Найти папку TData на компьютере
    
    Returns:
        str: Путь к папке tdata или None если не найдена
    """
    platform_name = detect_platform()
    
    paths = {
        'windows': [
            Path(os.path.expanduser("~")) / "AppData/Roaming/Telegram Desktop/tdata",
            Path(os.path.expanduser("~")) / "Telegram Desktop/tdata",
            # Альтернативные пути
            Path("C:/Users") / os.getlogin() / "AppData/Roaming/Telegram Desktop/tdata",
            Path("C:/Users") / os.getlogin() / "Telegram Desktop/tdata",
        ],
        'macos': [
            Path.home() / "Library/Application Support/Telegram Desktop/tdata",
        ],
        'linux': [
            Path.home() / ".local/share/Telegram Desktop/tdata",
            Path.home() / ".TelegramDesktop/tdata",
        ]
    }
    
    search_paths = paths.get(platform_name, [])
    
    for path in search_paths:
        if path.exists() and path.is_dir():
            # Проверяем наличие ключевых файлов tdata
            key_files = ['D877F783D5D3EF8C', 'key_datas']  # Типичные файлы tdata
            has_key_files = any((path / f).exists() for f in key_files)
            if has_key_files or len(list(path.glob('*'))) > 0:
                return str(path)
    
    return None


def find_all_tdata():
    """
    Найти все возможные папки tdata
    
    Returns:
        list: Список путей к папкам tdata
    """
    platform_name = detect_platform()
    found = []
    
    paths = {
        'windows': [
            Path(os.path.expanduser("~")) / "AppData/Roaming/Telegram Desktop/tdata",
            Path(os.path.expanduser("~")) / "Telegram Desktop/tdata",
        ],
        'macos': [
            Path.home() / "Library/Application Support/Telegram Desktop/tdata",
        ],
        'linux': [
            Path.home() / ".local/share/Telegram Desktop/tdata",
            Path.home() / ".TelegramDesktop/tdata",
        ]
    }
    
    for path in paths.get(platform_name, []):
        if path.exists() and path.is_dir():
            found.append(str(path))
    
    return found


if __name__ == "__main__":
    tdata = find_tdata()
    if tdata:
        print(f"✅ Найдена папка tdata: {tdata}")
    else:
        print("❌ Папка tdata не найдена")
        print(f"Проверенные пути: {find_all_tdata()}")

