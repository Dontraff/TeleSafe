"""
Система автоматического подключения к Telegram через официальные ключи
"""

from .telegram_connector import UniversalTelegramConnector
from .platform_detector import detect_platform
from .session_storage import SessionStorage

__all__ = ['UniversalTelegramConnector', 'detect_platform', 'SessionStorage']

