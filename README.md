# TeleSafe

Система защиты от угроз в Telegram с AI-анализом.

## Запуск

```bash
py start.py
```

Скрипт установит зависимости и запустит:
- **Backend** (порт 8020) — FastAPI сервер
- **Mini App** (порт 5173) — React веб-приложение
- **Bot** — Telegram бот

## Настройка

1. Установите `BOT_TOKEN` в `telegram-sentinel/telegram-bot/config.py`
2. Установите `OPENAI_API_KEY` в переменных окружения (`.env` файл в `telegram-sentinel/backend/`)

```env
OPENAI_API_KEY=sk-...
```

3. Для доступа к Mini App с телефона:
   - Установите ngrok: `ngrok http 5173`
   - Скопируйте HTTPS URL (например, `https://xxxx.ngrok-free.app`)
   - Вставьте в `telegram-sentinel/telegram-bot/config.py` в `MINI_APP_URL`

## Технологии

- **Backend**: FastAPI, SQLite, Telethon, OpenAI GPT
- **Mini App**: React, TypeScript, Vite, Tailwind CSS
- **Bot**: python-telegram-bot
- **Python 3.8+**, **Node.js 18+**

## Архитектура

- **Backend** (`telegram-sentinel/backend`) — FastAPI сервер на порту 8020
- **Mini App** (`telegram-miniapp`) — React приложение на порту 5173
- **Bot** (`telegram-sentinel/telegram-bot`) — Telegram бот
- **Forwarder** (`telegram-sentinel/forwarder`) — сбор сообщений через Telethon

## AI-анализ

Система работает в режиме AI-only: оценка риска формируется только ИИ (социальная инженерия + файлы + метаданные).
