"""
Быстрый тест системы подключения
"""
import asyncio
import sys
from pathlib import Path

# Добавляем родительскую директорию в путь
sys.path.insert(0, str(Path(__file__).parent.parent))

from session_system.telegram_connector import UniversalTelegramConnector
from session_system.session_storage import SessionStorage
from session_system.platform_detector import detect_platform, is_desktop, is_mobile


async def test_desktop():
    """Тест для десктопных платформ"""
    print("=" * 60)
    print("ТЕСТ: Автоматическое подключение через tdata")
    print("=" * 60)
    
    connector = UniversalTelegramConnector()
    storage = SessionStorage()
    
    print(f"Платформа: {detect_platform()}")
    print("Поиск папки tdata...")
    
    result = await connector.auto_connect()
    
    if result:
        print("\n✅ УСПЕХ!")
        print(f"Пользователь: {result['user']['first_name']} {result['user'].get('last_name', '')}")
        print(f"Username: @{result['user'].get('username', 'не установлен')}")
        print(f"Метод: {result['method']}")
        print(f"Путь tdata: {result.get('tdata_path', 'N/A')}")
        
        # Сохраняем
        saved_path = storage.save_session(result)
        print(f"\n💾 Сессия сохранена: {saved_path}")
        
        # Отключаемся
        await connector.disconnect()
        return True
    else:
        print("\n❌ Не удалось подключиться")
        print("Убедитесь, что:")
        print("  1. Telegram Desktop установлен")
        print("  2. Вы авторизованы в Telegram Desktop")
        print("  3. Telegram Desktop запускался хотя бы один раз")
        return False


async def test_mobile():
    """Тест для мобильных платформ"""
    print("=" * 60)
    print("ТЕСТ: Подключение для мобильных устройств")
    print("=" * 60)
    
    connector = UniversalTelegramConnector()
    storage = SessionStorage()
    
    platform = 'android' if detect_platform() == 'android' else 'ios'
    print(f"Платформа: {platform}")
    
    phone = input("\nВведите номер телефона (+79991234567): ").strip()
    if not phone:
        print("❌ Номер телефона обязателен")
        return False
    
    print("\n📲 Отправка кода...")
    if not await connector.request_mobile_code(phone, platform):
        print("❌ Ошибка отправки кода")
        return False
    
    print("✅ Код отправлен на телефон")
    code = input("Введите код из SMS: ").strip()
    if not code:
        print("❌ Код обязателен")
        return False
    
    password = input("Пароль 2FA (если есть, иначе Enter): ").strip() or None
    
    print("\n🔐 Авторизация...")
    result = await connector.connect_mobile(phone, code, platform, password)
    
    if result:
        print("\n✅ УСПЕХ!")
        print(f"Пользователь: {result['user']['first_name']}")
        print(f"Username: @{result['user'].get('username', 'не установлен')}")
        
        # Сохраняем
        saved_path = storage.save_session(result)
        print(f"\n💾 Сессия сохранена: {saved_path}")
        return True
    else:
        print("\n❌ Ошибка авторизации")
        return False


async def test_storage():
    """Тест хранения сессий"""
    print("=" * 60)
    print("ТЕСТ: Хранение сессий")
    print("=" * 60)
    
    storage = SessionStorage()
    
    sessions = storage.load_sessions()
    print(f"\n📚 Найдено сессий: {len(sessions)}")
    
    if sessions:
        print("\nСписок сессий:")
        for i, s in enumerate(sessions[:5], 1):  # Показываем первые 5
            user = s.get('user', {})
            print(f"  {i}. {user.get('first_name', 'Unknown')} "
                  f"({s.get('platform', 'unknown')}) - {s.get('created_at', 'N/A')}")
        
        latest = storage.get_latest_session()
        if latest:
            print(f"\n📌 Последняя сессия: {latest['user'].get('first_name')}")
            session_string = storage.get_session_string(latest)
            if session_string:
                print(f"   Сессия: {session_string[:50]}...")
    else:
        print("Нет сохраненных сессий")


async def main():
    """Главная функция"""
    print("\n" + "=" * 60)
    print("Telegram Auto-Connect System - Тест")
    print("=" * 60 + "\n")
    
    if is_desktop():
        success = await test_desktop()
    elif is_mobile():
        success = await test_mobile()
    else:
        print(f"❌ Неподдерживаемая платформа: {detect_platform()}")
        return
    
    if success:
        print("\n" + "=" * 60)
        await test_storage()
    
    print("\n" + "=" * 60)
    print("Тест завершен")
    print("=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nПрервано пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

