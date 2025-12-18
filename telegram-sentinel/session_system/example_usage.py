"""
Пример использования системы автоматического подключения к Telegram
"""
import asyncio
from .telegram_connector import UniversalTelegramConnector
from .session_storage import SessionStorage
from .platform_detector import detect_platform, is_desktop, is_mobile


async def main():
    """
    Основной пример использования
    """
    connector = UniversalTelegramConnector()
    storage = SessionStorage()
    
    print(f"🔍 Платформа: {detect_platform()}")
    
    # Автоматическое подключение для десктопа
    if is_desktop():
        print("\n💻 Попытка подключения через tdata...")
        result = await connector.auto_connect()
        
        if result:
            print(f"✅ Подключено успешно!")
            print(f"   Пользователь: {result['user']['first_name']} {result['user'].get('last_name', '')}")
            print(f"   Метод: {result['method']}")
            print(f"   Платформа: {result['platform']}")
            
            # Сохраняем сессию
            saved_path = storage.save_session(result)
            print(f"💾 Сессия сохранена: {saved_path}")
            
            # Отключаемся
            await connector.disconnect()
        else:
            print("❌ Не удалось подключиться автоматически")
            print("   Убедитесь, что Telegram Desktop установлен и авторизован")
    
    # Для мобильных устройств
    elif is_mobile():
        print("\n📱 Мобильная платформа обнаружена")
        platform = 'android' if detect_platform() == 'android' else 'ios'
        
        phone = input("Введите номер телефона (+79991234567): ").strip()
        
        # Запрашиваем код
        print("📲 Отправка кода...")
        if await connector.request_mobile_code(phone, platform):
            print("✅ Код отправлен на телефон")
            code = input("Введите код из SMS: ").strip()
            password = input("Пароль 2FA (если есть, иначе Enter): ").strip() or None
            
            # Подключаемся
            result = await connector.connect_mobile(phone, code, platform, password)
            
            if result:
                print(f"✅ Подключено успешно!")
                print(f"   Пользователь: {result['user']['first_name']}")
                
                # Сохраняем сессию
                saved_path = storage.save_session(result)
                print(f"💾 Сессия сохранена: {saved_path}")
            else:
                print("❌ Ошибка авторизации")
        else:
            print("❌ Ошибка отправки кода")
    
    # Показываем сохраненные сессии
    print("\n📚 Сохраненные сессии:")
    sessions = storage.list_sessions()
    if sessions:
        for i, s in enumerate(sessions, 1):
            print(f"  {i}. {s['user']} - {s['platform']} ({s['method']}) - {s['created_at']}")
    else:
        print("  Нет сохраненных сессий")


async def load_and_use_session():
    """
    Пример загрузки сохраненной сессии
    """
    storage = SessionStorage()
    
    # Получаем последнюю сессию
    latest = storage.get_latest_session()
    if not latest:
        print("❌ Нет сохраненных сессий")
        return
    
    print(f"📂 Загружена сессия: {latest['user']['first_name']}")
    session_string = storage.get_session_string(latest)
    
    if session_string:
        print(f"✅ Строка сессии: {session_string[:50]}...")
        print("   Теперь можно использовать эту сессию для подключения")
    else:
        print("❌ Не удалось извлечь строку сессии")


if __name__ == "__main__":
    print("=" * 50)
    print("Telegram Auto-Connect System")
    print("=" * 50)
    
    # Основной пример
    asyncio.run(main())
    
    # Пример загрузки сессии
    print("\n" + "=" * 50)
    asyncio.run(load_and_use_session())

