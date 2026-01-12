"""
Автоматическая регистрация приложения в Telegram через my.telegram.org
"""
import asyncio
import aiohttp
import re
from typing import Optional, Dict
try:
    from bs4 import BeautifulSoup  # optional dependency
except Exception:
    BeautifulSoup = None


class AutoApiRegistration:
    """
    Автоматическая регистрация приложения для получения API ID и API Hash
    """
    
    BASE_URL = "https://my.telegram.org"
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.phone_code_hash: Optional[str] = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def request_code(self, phone: str) -> bool:
        """
        Запросить код подтверждения
        
        Args:
            phone: Номер телефона в формате +79991234567
            
        Returns:
            bool: True если код отправлен
        """
        if BeautifulSoup is None:
            print("AutoApiRegistration: beautifulsoup4 не установлен. Установите: pip install beautifulsoup4")
            return False
        try:
            # Получаем страницу авторизации
            async with self.session.get(f"{self.BASE_URL}/auth") as resp:
                html = await resp.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Ищем форму авторизации
                form = soup.find('form', {'method': 'post'})
                if not form:
                    return False
                
                # Отправляем запрос на код
                data = {
                    'phone': phone
                }
                
                async with self.session.post(
                    f"{self.BASE_URL}/auth/send_password",
                    data=data,
                    allow_redirects=False
                ) as resp:
                    if resp.status == 200:
                        # Парсим ответ для получения phone_code_hash
                        result = await resp.json()
                        self.phone_code_hash = result.get('phone_code_hash')
                        return True
                    return False
        except Exception as e:
            print(f"Ошибка запроса кода: {e}")
            return False
    
    async def confirm_code(self, phone: str, code: str, password: Optional[str] = None) -> bool:
        """
        Подтвердить код и авторизоваться
        
        Args:
            phone: Номер телефона
            code: Код из SMS
            password: Пароль 2FA (если требуется)
            
        Returns:
            bool: True если авторизация успешна
        """
        try:
            data = {
                'phone': phone,
                'phone_code': code,
            }
            
            if self.phone_code_hash:
                data['phone_code_hash'] = self.phone_code_hash
            
            if password:
                data['password'] = password
            
            async with self.session.post(
                f"{self.BASE_URL}/auth/login",
                data=data
            ) as resp:
                if resp.status == 200:
                    # Проверяем наличие cookies для авторизации
                    cookies = self.session.cookie_jar
                    return len(cookies) > 0
                return False
        except Exception as e:
            print(f"Ошибка подтверждения кода: {e}")
            return False
    
    async def create_app(self, app_title: str, app_shortname: str, url: str = "", platform: str = "android") -> Optional[Dict]:
        """
        Создать новое приложение
        
        Args:
            app_title: Название приложения
            app_shortname: Короткое имя (без пробелов)
            url: URL приложения (опционально)
            platform: Платформа (android/ios/web/desktop)
            
        Returns:
            dict: {'api_id': int, 'api_hash': str} или None
        """
        try:
            # Переходим на страницу создания приложения
            async with self.session.get(f"{self.BASE_URL}/apps") as resp:
                html = await resp.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Ищем форму создания приложения
                form = soup.find('form', {'id': 'app-create-form'})
                if not form:
                    # Пробуем найти форму по другому селектору
                    form = soup.find('form', {'method': 'post'})
                
                if not form:
                    print("Форма создания приложения не найдена")
                    return None
                
                # Подготавливаем данные
                data = {
                    'app_title': app_title,
                    'app_shortname': app_shortname,
                    'app_url': url,
                    'app_platform': platform,
                }
                
                # Отправляем запрос
                async with self.session.post(
                    f"{self.BASE_URL}/apps/create",
                    data=data
                ) as resp:
                    if resp.status == 200:
                        html = await resp.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Ищем API ID и API Hash в ответе
                        api_id_elem = soup.find('span', {'class': 'api_id'})
                        api_hash_elem = soup.find('span', {'class': 'api_hash'})
                        
                        if api_id_elem and api_hash_elem:
                            api_id = int(api_id_elem.text.strip())
                            api_hash = api_hash_elem.text.strip()
                            
                            return {
                                'api_id': api_id,
                                'api_hash': api_hash
                            }
                        
                        # Альтернативный метод: парсим из текста
                        text = soup.get_text()
                        api_id_match = re.search(r'api_id[:\s]+(\d+)', text, re.IGNORECASE)
                        api_hash_match = re.search(r'api_hash[:\s]+([a-f0-9]+)', text, re.IGNORECASE)
                        
                        if api_id_match and api_hash_match:
                            return {
                                'api_id': int(api_id_match.group(1)),
                                'api_hash': api_hash_match.group(1)
                            }
                    
                    return None
        except Exception as e:
            print(f"Ошибка создания приложения: {e}")
            return None
    
    async def auto_register(self, phone: str, code: str, app_title: str = "Telegram Sentinel", app_shortname: str = "telesafe") -> Optional[Dict]:
        """
        Полностью автоматическая регистрация: запрос кода, подтверждение, создание приложения
        
        Args:
            phone: Номер телефона
            code: Код из SMS
            app_title: Название приложения
            app_shortname: Короткое имя
            
        Returns:
            dict: {'api_id': int, 'api_hash': str} или None
        """
        # Запрашиваем код
        if not await self.request_code(phone):
            print("Не удалось запросить код")
            return None
        
        # Подтверждаем код
        if not await self.confirm_code(phone, code):
            print("Не удалось подтвердить код")
            return None
        
        # Создаем приложение
        return await self.create_app(app_title, app_shortname)


async def main():
    """
    Пример использования
    """
    phone = input("Введите номер телефона (+79991234567): ")
    
    async with AutoApiRegistration() as reg:
        if await reg.request_code(phone):
            print("Код отправлен!")
            code = input("Введите код из SMS: ")
            
            credentials = await reg.auto_register(phone, code)
            if credentials:
                print(f"✅ Приложение создано!")
                print(f"API ID: {credentials['api_id']}")
                print(f"API Hash: {credentials['api_hash']}")
            else:
                print("❌ Не удалось создать приложение")


if __name__ == "__main__":
    asyncio.run(main())

