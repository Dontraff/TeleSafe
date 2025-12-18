"""
Основной коннектор для автоматического подключения к Telegram
"""
import os
from typing import Optional, Dict
from telethon import TelegramClient
from telethon.sessions import SQLiteSession, StringSession

from .platform_detector import detect_platform, is_desktop, is_mobile
from .tdata_finder import find_tdata
from .mobile_auth import MobileAuth


class UniversalTelegramConnector:
    """
    Универсальный коннектор для автоматического подключения к Telegram
    через официальные ключи для всех платформ
    """
    
    # Официальные ключи Telegram Desktop
    DESKTOP_API_ID = 2040
    DESKTOP_API_HASH = "b18441a1ff607e10a989891a5462e627"
    
    def __init__(self):
        self.platform = detect_platform()
        self.client: Optional[TelegramClient] = None
    
    async def auto_connect(self) -> Optional[Dict]:
        """
        Автоматическое подключение в зависимости от платформы
        
        Returns:
            dict: {
                'session': str,  # Сессия в формате строки
                'user': dict,     # Информация о пользователе
                'platform': str,  # Платформа
                'method': str     # Метод подключения ('tdata' или 'mobile')
            } или None если подключение невозможно
        """
        if is_desktop():
            return await self._connect_tdata()
        elif is_mobile():
            # Для мобильных нужен номер телефона и код
            return None
        else:
            print(f"Неподдерживаемая платформа: {self.platform}")
            return None
    
    async def _connect_tdata(self) -> Optional[Dict]:
        """
        Подключение через TData (Telegram Desktop)
        
        Returns:
            dict с информацией о сессии или None
        """
        tdata_path = find_tdata()
        if not tdata_path:
            print("❌ Папка tdata не найдена")
            return None
        
        print(f"✅ Найдена папка tdata: {tdata_path}")
        
        try:
            # Используем SQLiteSession для работы с tdata
            # Telethon может работать с tdata через SQLiteSession, указывая путь к папке
            session = SQLiteSession(tdata_path)
            client = TelegramClient(
                session,
                self.DESKTOP_API_ID,
                self.DESKTOP_API_HASH,
                device_model="Telegram Desktop"
            )
            
            await client.connect()
            
            if await client.is_user_authorized():
                me = await client.get_me()
                
                # Экспортируем сессию в строковый формат для переносимости
                # Используем встроенный метод экспорта сессии (если доступен)
                session_string = None
                try:
                    # Пробуем экспортировать сессию через встроенный метод
                    if hasattr(client, 'export_session'):
                        session_string = await client.export_session()
                except Exception:
                    pass
                
                # Если экспорт не сработал, создаем StringSession из текущей сессии
                if not session_string:
                    try:
                        string_session = StringSession()
                        # Копируем данные из SQLiteSession
                        if hasattr(session, 'dc_id') and session.dc_id:
                            server = getattr(session, 'server_address', None) or '149.154.167.50'
                            port = getattr(session, 'port', None) or 443
                            string_session.set_dc(session.dc_id, server, port)
                        if hasattr(session, 'auth_key') and session.auth_key:
                            string_session.auth_key = session.auth_key
                        session_string = string_session.save()
                    except Exception as e:
                        print(f"Предупреждение: не удалось экспортировать сессию: {e}")
                        # Используем путь к tdata как идентификатор
                        session_string = f"tdata:{tdata_path}"
                
                user_info = {
                    'id': me.id,
                    'first_name': me.first_name,
                    'last_name': me.last_name,
                    'username': me.username,
                    'phone': me.phone
                }
                
                self.client = client
                
                return {
                    'session': session_string,
                    'user': user_info,
                    'platform': self.platform,
                    'method': 'tdata',
                    'tdata_path': tdata_path
                }
            else:
                await client.disconnect()
                print("❌ Сессия не авторизована")
                return None
                
        except Exception as e:
            print(f"❌ Ошибка подключения через tdata: {e}")
            return None
    
    async def connect_mobile(self, phone: str, code: str, platform: str = 'android', password: Optional[str] = None) -> Optional[Dict]:
        """
        Подключение для мобильных устройств
        
        Args:
            phone: Номер телефона
            code: Код из SMS
            platform: 'android' или 'ios'
            password: Пароль 2FA (если требуется)
            
        Returns:
            dict с информацией о сессии или None
        """
        try:
            auth = MobileAuth(platform)
            session_string = await auth.login(phone, code, password)
            
            if session_string:
                # Проверяем сессию
                user_info = await auth.verify_session(session_string)
                if user_info:
                    return {
                        'session': session_string,
                        'user': user_info,
                        'platform': platform,
                        'method': 'mobile'
                    }
            
            return None
            
        except Exception as e:
            print(f"❌ Ошибка подключения для мобильных: {e}")
            return None
    
    async def request_mobile_code(self, phone: str, platform: str = 'android') -> bool:
        """
        Запросить код для мобильного устройства
        
        Args:
            phone: Номер телефона
            platform: 'android' или 'ios'
            
        Returns:
            bool: True если код отправлен
        """
        try:
            auth = MobileAuth(platform)
            return await auth.request_code(phone)
        except Exception as e:
            print(f"❌ Ошибка запроса кода: {e}")
            return False
    
    async def disconnect(self):
        """Отключиться от Telegram"""
        if self.client:
            await self.client.disconnect()
            self.client = None
    
    def get_client(self) -> Optional[TelegramClient]:
        """Получить текущий клиент (только для tdata подключений)"""
        return self.client


if __name__ == "__main__":
    import asyncio
    
    async def test():
        connector = UniversalTelegramConnector()
        print(f"Платформа: {connector.platform}")
        
        if is_desktop():
            result = await connector.auto_connect()
            if result:
                print(f"✅ Подключено: {result['user']['first_name']}")
                print(f"Метод: {result['method']}")
                print(f"Сессия: {result['session'][:50]}...")
            else:
                print("❌ Не удалось подключиться")
        else:
            print("Для мобильных устройств используйте connect_mobile()")
    
    asyncio.run(test())

