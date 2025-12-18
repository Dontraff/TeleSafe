"""
Авторизация для мобильных платформ (Android/iOS) через официальные ключи
"""
from telethon import TelegramClient
from telethon.sessions import StringSession
from typing import Optional, Dict


class MobileAuth:
    """
    Авторизация для мобильных устройств через официальные ключи Telegram
    """
    
    # Официальные ключи Telegram для мобильных платформ
    OFFICIAL_KEYS = {
        'android': {
            'api_id': 4,
            'api_hash': '014b35b6184100b085b0d0572f9b5103'
        },
        'ios': {
            'api_id': 1,
            'api_hash': 'b6f154c470c6e7c6d2c7c5b9c7e7c9b5'
        }
    }
    
    def __init__(self, platform: str = 'android'):
        """
        Args:
            platform: 'android' или 'ios'
        """
        if platform not in self.OFFICIAL_KEYS:
            raise ValueError(f"Неподдерживаемая платформа: {platform}")
        self.platform = platform
        self.keys = self.OFFICIAL_KEYS[platform]
    
    async def request_code(self, phone: str) -> bool:
        """
        Запросить код подтверждения
        
        Args:
            phone: Номер телефона в формате +79991234567
            
        Returns:
            bool: True если код отправлен успешно
        """
        try:
            session = StringSession()
            client = TelegramClient(
                session,
                self.keys['api_id'],
                self.keys['api_hash'],
                device_model=f"Telegram {self.platform.capitalize()}"
            )
            
            await client.connect()
            await client.send_code_request(phone)
            await client.disconnect()
            return True
        except Exception as e:
            print(f"Ошибка запроса кода: {e}")
            return False
    
    async def login(self, phone: str, code: str, password: Optional[str] = None) -> Optional[str]:
        """
        Вход по номеру и коду
        
        Args:
            phone: Номер телефона
            code: Код из SMS
            password: Пароль 2FA (если требуется)
            
        Returns:
            str: Сессия в формате строки или None при ошибке
        """
        try:
            session = StringSession()
            client = TelegramClient(
                session,
                self.keys['api_id'],
                self.keys['api_hash'],
                device_model=f"Telegram {self.platform.capitalize()}"
            )
            
            await client.connect()
            
            try:
                await client.sign_in(phone=phone, code=code)
            except Exception as e:
                # Если нужен пароль 2FA
                if "password" in str(e).lower() or "two" in str(e).lower():
                    if not password:
                        raise ValueError("Требуется пароль двухфакторной аутентификации")
                    await client.sign_in(password=password)
                else:
                    raise
            
            if await client.is_user_authorized():
                session_string = client.session.save()
                await client.disconnect()
                return session_string
            
            await client.disconnect()
            return None
            
        except Exception as e:
            print(f"Ошибка авторизации: {e}")
            return None
    
    async def verify_session(self, session_string: str) -> Optional[Dict]:
        """
        Проверить валидность сессии
        
        Args:
            session_string: Сессия в формате строки
            
        Returns:
            dict: Информация о пользователе или None
        """
        try:
            session = StringSession(session_string)
            client = TelegramClient(
                session,
                self.keys['api_id'],
                self.keys['api_hash'],
                device_model=f"Telegram {self.platform.capitalize()}"
            )
            
            await client.connect()
            
            if await client.is_user_authorized():
                me = await client.get_me()
                user_info = {
                    'id': me.id,
                    'first_name': me.first_name,
                    'last_name': me.last_name,
                    'username': me.username,
                    'phone': me.phone
                }
                await client.disconnect()
                return user_info
            
            await client.disconnect()
            return None
            
        except Exception as e:
            print(f"Ошибка проверки сессии: {e}")
            return None


if __name__ == "__main__":
    import asyncio
    
    async def test():
        auth = MobileAuth('android')
        phone = input("Введите номер телефона: ")
        
        if await auth.request_code(phone):
            print("Код отправлен!")
            code = input("Введите код: ")
            session = await auth.login(phone, code)
            if session:
                print(f"✅ Авторизация успешна! Сессия: {session[:50]}...")
            else:
                print("❌ Ошибка авторизации")
        else:
            print("❌ Ошибка отправки кода")
    
    asyncio.run(test())

