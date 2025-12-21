# 🛡️ Telesafe - Система родительского контроля для Android

Комплексная система защиты детей в цифровом и реальном мире.

## 🚀 Быстрый старт

### Бекенд
```bash
cd telegram-sentinel
pip install -r requirements.txt
# Создайте .env файл с OPENAI_API_KEY
python main.py
```

### Android
1. Откройте проект в Android Studio
2. Настройте URL бекенда в `MainActivity.kt`
3. Соберите APK: `gradlew.bat assembleDebug`

## 📚 Документация

**Полное описание функционала:** [PROJECT_FUNCTIONALITY.md](PROJECT_FUNCTIONALITY.md)

## ✨ Основные функции

- 🤖 **AI-анализ сообщений** — обнаружение мошенничества, буллинга, груминга
- 📁 **Анализ файлов** — автоматическая блокировка опасных файлов
- 📍 **GPS-трекинг** — отслеживание местоположения в реальном времени
- ⏱️ **Контроль времени** — лимиты использования устройства и приложений
- 🔔 **Уведомления** — автоматические алерты родителям о угрозах
- 📊 **Статистика** — отчеты об использовании и активности

## 🔧 Технологии

**Backend:** FastAPI, SQLite, Telethon, OpenAI GPT  
**Android:** Kotlin, Jetpack Compose, Room, Retrofit, Coroutines

---

Подробности в [PROJECT_FUNCTIONALITY.md](PROJECT_FUNCTIONALITY.md)
