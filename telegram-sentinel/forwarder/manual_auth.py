"""
Ручная авторизация Telegram сессии через терминал
Позволяет ввести код и 2FA вручную, сохраняет session_string в БД
"""
import asyncio
import sys
import os
from pathlib import Path
import sqlite3
import json

from telethon import TelegramClient
from telethon.sessions import StringSession


def safe_input(prompt: str) -> str:
    """Безопасный ввод, работающий в PowerShell и обычном терминале"""
    try:
        # Пробуем обычный input
        if sys.stdin.isatty():
            return input(prompt).strip()
        else:
            # Если stdin не TTY, читаем из него напрямую
            print(prompt, end='', flush=True)
            line = sys.stdin.readline()
            return line.strip() if line else ""
    except (EOFError, KeyboardInterrupt):
        print("\n⚠️ Ввод прерван")
        return ""
    except Exception as e:
        print(f"\n⚠️ Ошибка ввода: {e}")
        return ""

# Путь к базе данных
ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "backend" / "database.db"

# Официальные ключи Telegram
OFFICIAL_KEYS = {
    'android': {
        'api_id': 4,
        'api_hash': '014b35b6184100b085b0d0572f9b5103'
    },
    'ios': {
        'api_id': 1,
        'api_hash': 'b6f154c470c6e7c6d2c7c5b9c7e7c9b5'
    },
    'desktop': {
        'api_id': 2040,
        'api_hash': 'b18441a1ff607e10a989891a5462e627'
    },
    'web': {
        'api_id': 2040,
        'api_hash': 'b18441a1ff607e10a989891a5462e627'
    }
}


def get_config_from_db():
    """Получить конфигурацию из БД"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT api_id, api_hash, phone, session_string FROM child_config WHERE id = 1")
    row = cur.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return {"api_id": None, "api_hash": None, "phone": None, "session_string": None}


def save_session_to_db(session_string: str):
    """Сохранить session_string в БД"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "UPDATE child_config SET session_string = ? WHERE id = 1",
        (session_string,)
    )
    conn.commit()
    conn.close()
    print(f"✅ Сессия сохранена в БД (длина: {len(session_string)} символов)")


async def manual_auth():
    """Ручная авторизация через терминал"""
    print("=" * 60)
    print("🔐 Ручная авторизация Telegram сессии")
    print("=" * 60)
    
    # Получаем конфигурацию из БД
    config = get_config_from_db()
    
    # Выбор платформы
    if not config.get("api_id") or not config.get("api_hash"):
        print("\n📱 Выберите платформу:")
        print("1. Android")
        print("2. iOS")
        print("3. Desktop (Windows/Mac/Linux)")
        print("4. Web")
        choice = safe_input("Ваш выбор (1-4): ")
        
        if not choice:
            print("❌ Выбор платформы обязателен!")
            return
        
        platform_map = {"1": "android", "2": "ios", "3": "desktop", "4": "web"}
        platform = platform_map.get(choice, "android")
        keys = OFFICIAL_KEYS[platform]
        api_id = keys['api_id']
        api_hash = keys['api_hash']
        print(f"✅ Выбрана платформа: {platform} (API ID: {api_id})")
    else:
        api_id = config["api_id"]
        api_hash = config["api_hash"]
        print(f"✅ Используются сохраненные ключи (API ID: {api_id})")
    
    # Номер телефона
    phone = config.get("phone")
    if not phone:
        phone = safe_input("\n📞 Введите номер телефона (например, +79991234567): ")
        if not phone:
            print("❌ Номер телефона обязателен!")
            return
    
    print(f"📞 Номер телефона: {phone}")
    
    # Создаем клиент с StringSession для переносимости
    print("\n🔧 Создаю клиент...")
    session = StringSession()
    client = TelegramClient(session, api_id, api_hash)
    
    try:
        await client.connect()
        
        if not await client.is_user_authorized():
            print("\n📨 Запрашиваю код подтверждения...")
            try:
                await client.send_code_request(phone)
                print("✅ Код отправлен на телефон!")
            except Exception as e:
                print(f"❌ Ошибка при запросе кода: {e}")
                return
            
            # Ввод кода
            code = safe_input("\n🔑 Введите код из SMS: ")
            if not code:
                print("❌ Код обязателен!")
                return
            
            try:
                await client.sign_in(phone=phone, code=code)
                print("✅ Авторизация по коду успешна!")
            except Exception as e:
                error_str = str(e).lower()
                if "password" in error_str or "two" in error_str or "2fa" in error_str:
                    # Требуется пароль 2FA
                    password = safe_input("\n🔒 Введите пароль двухфакторной аутентификации: ")
                    if not password:
                        print("❌ Пароль обязателен!")
                        return
                    try:
                        await client.sign_in(password=password)
                        print("✅ Авторизация с 2FA успешна!")
                    except Exception as e2:
                        print(f"❌ Ошибка при вводе пароля: {e2}")
                        return
                else:
                    print(f"❌ Ошибка при вводе кода: {e}")
                    return
        
        # Проверяем авторизацию
        if not await client.is_user_authorized():
            print("❌ Сессия не авторизована!")
            return
        
        # Получаем информацию о пользователе
        me = await client.get_me()
        print(f"\n✅ Авторизован как: {me.first_name} {me.last_name or ''} (@{me.username or 'нет username'})")
        
        # Экспортируем сессию в строку
        session_string = session.save()
        print(f"\n💾 Экспортирую сессию...")
        print(f"📏 Длина session_string: {len(session_string)} символов")
        
        # Сохраняем в БД
        save_session_to_db(session_string)
        
        # Обновляем номер телефона в БД, если его не было
        if not config.get("phone"):
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute(
                "UPDATE child_config SET phone = ?, api_id = ?, api_hash = ? WHERE id = 1",
                (phone, api_id, api_hash)
            )
            conn.commit()
            conn.close()
            print("✅ Номер телефона и ключи сохранены в БД")
        
        print("\n" + "=" * 60)
        print("🎉 Авторизация завершена успешно!")
        print("=" * 60)
        print("\nТеперь можно запустить forwarder командой:")
        print("  python forwarder.py --mode run")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.disconnect()


if __name__ == "__main__":
    try:
        asyncio.run(manual_auth())
    except KeyboardInterrupt:
        print("\n\n⚠️ Прервано пользователем")
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()

