# config.py - Конфигурация Telegram Sentinel

# Вставьте токен вашего бота
BOT_TOKEN = "8062788099:AAFdoNJbeDfwG3EUWb-FY2ZL5NTQ8SqRm0c"

# URL мини-приложения (будет тот же что и API сервер)
# Для локальной разработки:
LOCAL_URL = "http://localhost:8020"

# Для продакшена через ngrok:
NGROK_URL = "https://sledlike-loris-sunnily.ngrok-free.dev"

# Используемый URL (замените на NGROK_URL при деплое)
MINI_APP_URL = NGROK_URL

# URL бэкенда (теперь тот же что и мини-приложение)
BACKEND_API = MINI_APP_URL

# Необязательный chat_id родителя для прямых оповещений
PARENT_CHAT_ID = 1010417629

# Настройки для WebApp
WEBAPP_CONFIG = {
    "width": "full",
    "height": "full",
    "bg_color": "#05060a",
    "text_color": "#e9edf5",
}