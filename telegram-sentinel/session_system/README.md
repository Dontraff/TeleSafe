# 🔌 Система автоматического подключения к Telegram

Техническая система для автоматического подключения к Telegram через официальные ключи для всех платформ.

## 📋 Возможности

- ✅ **Автоматическое подключение через tdata** (Windows/macOS/Linux)
- ✅ **Подключение для мобильных** (Android/iOS) через официальные ключи
- ✅ **Хранение и управление сессиями**
- ✅ **Работа без UI** - только техническая часть

## 🏗️ Структура

```
session_system/
├── platform_detector.py    # Определение ОС
├── tdata_finder.py         # Поиск папки tdata
├── mobile_auth.py          # Авторизация для мобильных
├── telegram_connector.py   # Основной коннектор
├── session_storage.py       # Хранение сессий
└── example_usage.py        # Примеры использования
```

## 🚀 Быстрый старт

### Для компьютера (Windows/macOS/Linux)

```python
import asyncio
from session_system import UniversalTelegramConnector, SessionStorage

async def main():
    connector = UniversalTelegramConnector()
    storage = SessionStorage()
    
    # Автоматическое подключение
    result = await connector.auto_connect()
    
    if result:
        print(f"✅ Подключено: {result['user']['first_name']}")
        # Сохраняем сессию
        storage.save_session(result)
    else:
        print("❌ Не удалось подключиться")

asyncio.run(main())
```

### Для мобильных устройств (Android/iOS)

```python
import asyncio
from session_system import UniversalTelegramConnector, SessionStorage

async def main():
    connector = UniversalTelegramConnector()
    storage = SessionStorage()
    
    phone = "+79991234567"
    platform = "android"  # или "ios"
    
    # Запрашиваем код
    if await connector.request_mobile_code(phone, platform):
        code = input("Введите код из SMS: ")
        password = input("Пароль 2FA (если есть): ") or None
        
        # Подключаемся
        result = await connector.connect_mobile(phone, code, platform, password)
        
        if result:
            print(f"✅ Подключено: {result['user']['first_name']}")
            storage.save_session(result)

asyncio.run(main())
```

## 📖 API

### `UniversalTelegramConnector`

#### `auto_connect() -> Optional[Dict]`
Автоматическое подключение для десктопных платформ через tdata.

**Returns:**
```python
{
    'session': str,           # Сессия в формате строки
    'user': dict,            # Информация о пользователе
    'platform': str,         # Платформа (windows/macos/linux)
    'method': 'tdata',       # Метод подключения
    'tdata_path': str       # Путь к папке tdata
}
```

#### `connect_mobile(phone, code, platform='android', password=None) -> Optional[Dict]`
Подключение для мобильных устройств.

**Parameters:**
- `phone` (str): Номер телефона (+79991234567)
- `code` (str): Код из SMS
- `platform` (str): 'android' или 'ios'
- `password` (str, optional): Пароль 2FA

#### `request_mobile_code(phone, platform='android') -> bool`
Запросить код подтверждения для мобильного устройства.

### `SessionStorage`

#### `save_session(session_data: Dict) -> str`
Сохранить сессию в файл.

#### `load_sessions() -> List[Dict]`
Загрузить все сохраненные сессии.

#### `get_latest_session(user_id: Optional[int] = None) -> Optional[Dict]`
Получить последнюю сессию (опционально для конкретного пользователя).

## 🔑 Официальные ключи

### Telegram Desktop
- **API ID:** `2040`
- **API Hash:** `b18441a1ff607e10a989891a5462e627`

### Android
- **API ID:** `4`
- **API Hash:** `014b35b6184100b085b0d0572f9b5103`

### iOS
- **API ID:** `1`
- **API Hash:** `b6f154c470c6e7c6d2c7c5b9c7e7c9b5`

## 📁 Расположение tdata

### Windows
- `%APPDATA%\Telegram Desktop\tdata`
- `C:\Users\<username>\AppData\Roaming\Telegram Desktop\tdata`

### macOS
- `~/Library/Application Support/Telegram Desktop/tdata`

### Linux
- `~/.local/share/Telegram Desktop/tdata`
- `~/.TelegramDesktop/tdata`

## 💾 Хранение сессий

По умолчанию сессии сохраняются в:
- **Windows:** `C:\Users\<username>\.telegram_guardian\`
- **macOS/Linux:** `~/.telegram_guardian/`

Формат файла: `session_<user_id>_<timestamp>.json`

## ⚠️ Важно

1. **tdata работает только если Telegram Desktop установлен и авторизован**
2. **Для мобильных устройств нужен номер телефона и код из SMS**
3. **Сессии хранятся в открытом виде - защищайте их!**
4. **Официальные ключи могут изменяться Telegram**

## 🔧 Примеры

### Загрузка сохраненной сессии

```python
from session_system import SessionStorage
from telethon import TelegramClient
from telethon.sessions import StringSession

storage = SessionStorage()
latest = storage.get_latest_session()

if latest:
    session_string = storage.get_session_string(latest)
    client = TelegramClient(StringSession(session_string), api_id, api_hash)
    await client.connect()
    # Используем клиент...
```

### Использование сессии из tdata

```python
from session_system import UniversalTelegramConnector

connector = UniversalTelegramConnector()
result = await connector.auto_connect()

if result:
    # Получаем клиент для работы
    client = connector.get_client()
    # Используем client для работы с Telegram API
```

## 🐛 Устранение проблем

### tdata не найдена
- Убедитесь, что Telegram Desktop установлен
- Проверьте, что вы авторизованы в Telegram Desktop
- Запустите Telegram Desktop хотя бы один раз

### Ошибка авторизации на мобильных
- Проверьте правильность номера телефона
- Убедитесь, что код из SMS введен правильно
- Если включена 2FA, укажите пароль

### Сессия не сохраняется
- Проверьте права доступа к директории `~/.telegram_guardian`
- Убедитесь, что достаточно места на диске

## 📝 Лицензия

Техническая система для использования в проекте Telegram Sentinel.

