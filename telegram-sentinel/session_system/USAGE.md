# 🚀 Быстрое использование

## Для компьютера (Windows/macOS/Linux)

### Автоматическое подключение через tdata

```bash
cd telegram-sentinel
python session_system/quick_test.py
```

Или в коде:

```python
import asyncio
from session_system import UniversalTelegramConnector, SessionStorage

async def main():
    connector = UniversalTelegramConnector()
    result = await connector.auto_connect()
    
    if result:
        print(f"✅ Подключено: {result['user']['first_name']}")
        storage = SessionStorage()
        storage.save_session(result)

asyncio.run(main())
```

## Для мобильных (Android/iOS)

```python
import asyncio
from session_system import UniversalTelegramConnector, SessionStorage

async def main():
    connector = UniversalTelegramConnector()
    storage = SessionStorage()
    
    phone = "+79991234567"
    platform = "android"  # или "ios"
    
    # 1. Запрашиваем код
    if await connector.request_mobile_code(phone, platform):
        code = input("Введите код: ")
        
        # 2. Подключаемся
        result = await connector.connect_mobile(phone, code, platform)
        
        if result:
            storage.save_session(result)
            print("✅ Готово!")

asyncio.run(main())
```

## Использование сохраненной сессии

```python
from session_system import SessionStorage
from telethon import TelegramClient
from telethon.sessions import StringSession

storage = SessionStorage()
latest = storage.get_latest_session()

if latest:
    session_string = storage.get_session_string(latest)
    
    # Используем с любыми API ключами
    client = TelegramClient(
        StringSession(session_string),
        api_id=2040,  # или другие ключи
        api_hash="b18441a1ff607e10a989891a5462e627"
    )
    
    await client.connect()
    # Работаем с клиентом...
```

## Интеграция в существующий forwarder

Можно использовать для автоматического подключения в `forwarder/forwarder.py`:

```python
from session_system import UniversalTelegramConnector

# Автоматическое подключение
connector = UniversalTelegramConnector()
result = await connector.auto_connect()

if result:
    # Используем клиент напрямую
    client = connector.get_client()
    # Или сохраняем сессию и используем позже
    session_string = result['session']
```

## Требования

- `telethon` - уже установлен в проекте
- Telegram Desktop установлен и авторизован (для tdata)
- Номер телефона (для мобильных)

## Где хранятся сессии?

- **Windows:** `C:\Users\<username>\.telegram_guardian\`
- **macOS/Linux:** `~/.telegram_guardian/`

