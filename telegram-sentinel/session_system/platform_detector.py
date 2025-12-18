"""
Определение платформы (Windows/macOS/Linux/Android/iOS)
"""
import platform
import os


def detect_platform():
    """
    Определяет текущую платформу
    
    Returns:
        str: 'windows', 'macos', 'linux', 'android', 'ios', или 'unknown'
    """
    system = platform.system().lower()
    
    if system == 'windows':
        return 'windows'
    elif system == 'darwin':
        return 'macos'
    elif system == 'linux':
        # Проверяем Android
        if 'android' in platform.platform().lower():
            return 'android'
        return 'linux'
    else:
        return 'unknown'


def is_desktop():
    """Проверка, является ли платформа десктопной"""
    plat = detect_platform()
    return plat in ['windows', 'macos', 'linux']


def is_mobile():
    """Проверка, является ли платформа мобильной"""
    plat = detect_platform()
    return plat in ['android', 'ios']


if __name__ == "__main__":
    print(f"Платформа: {detect_platform()}")
    print(f"Десктоп: {is_desktop()}")
    print(f"Мобильная: {is_mobile()}")

