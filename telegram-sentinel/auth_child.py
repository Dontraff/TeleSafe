"""
Скрипт для ручной авторизации аккаунта ребенка через терминал
"""
import asyncio
import sys
from pathlib import Path

from telethon import TelegramClient

# Путь к сессии
ROOT = Path(__file__).resolve().parent
SESSION_PATH = ROOT / "forwarder" / "session_child"


async def main():
    print("=" * 60)
    print("Авторизация аккаунта ребенка для Telegram Sentinel")
    print("=" * 60)
    print()
    
    # Запрашиваем API ID
    while True:
        api_id_str = input("Введите API ID (число): ").strip()
        try:
            api_id = int(api_id_str)
            break
        except ValueError:
            print("❌ Ошибка: API ID должен быть числом. Попробуйте снова.")
    
    # Запрашиваем API Hash
    api_hash = input("Введите API Hash: ").strip()
    if not api_hash:
        print("❌ Ошибка: API Hash не может быть пустым")
        sys.exit(1)
    
    # Запрашиваем номер телефона
    phone = input("Введите номер телефона (например, +79991234567): ").strip()
    if not phone:
        print("❌ Ошибка: Номер телефона не может быть пустым")
        sys.exit(1)
    
    print()
    print("Подключение к Telegram...")
    
    # Создаем клиент
    client = TelegramClient(str(SESSION_PATH), api_id, api_hash)
    
    try:
        await client.connect()
        
        # Проверяем, авторизован ли уже
        if await client.is_user_authorized():
            me = await client.get_me()
            print(f"✅ Уже авторизован как: {me.first_name} {me.last_name or ''} (@{me.username or 'без username'})")
            print(f"   Телефон: {me.phone}")
            print()
            response = input("Хотите переавторизоваться? (y/n): ").strip().lower()
            if response != 'y':
                print("Авторизация отменена.")
                return
        
        # Запрашиваем код
        print()
        print("Запрашиваю код авторизации...")
        await client.send_code_request(phone)
        print("✅ Код отправлен на ваш телефон!")
        print()
        
        # Вводим код
        code = input("Введите код из SMS: ").strip()
        if not code:
            print("❌ Ошибка: Код не может быть пустым")
            return
        
        # Авторизуемся
        print()
        print("Авторизация...")
        try:
            await client.sign_in(phone=phone, code=code)
        except Exception as e:
            # Если нужен пароль 2FA
            if "password" in str(e).lower() or "two" in str(e).lower():
                password = input("Введите пароль двухфакторной аутентификации: ").strip()
                await client.sign_in(password=password)
            else:
                raise
        
        # Проверяем авторизацию
        if await client.is_user_authorized():
            me = await client.get_me()
            print()
            print("=" * 60)
            print("✅ АВТОРИЗАЦИЯ УСПЕШНА!")
            print("=" * 60)
            print(f"Имя: {me.first_name} {me.last_name or ''}")
            print(f"Username: @{me.username or 'не установлен'}")
            print(f"Телефон: {me.phone}")
            print(f"ID: {me.id}")
            print()
            print(f"Сессия сохранена в: {SESSION_PATH}.session")
            print("Теперь можно запускать forwarder!")
        else:
            print("❌ Ошибка: Авторизация не прошла")
    
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await client.disconnect()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nАвторизация отменена пользователем.")
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()

