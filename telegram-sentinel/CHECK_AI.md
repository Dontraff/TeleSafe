# 🔍 Как проверить работу AI анализа

## Способ 1: Через API (быстро)

Откройте в браузере:
```
http://localhost:8020/api/ai/status
```

Вы увидите JSON с информацией:
```json
{
  "available": true,
  "key_configured": true,
  "client_ready": true,
  "message": "AI анализ активен и готов к работе"
}
```

### Возможные статусы:

✅ **Работает:**
```json
{
  "available": true,
  "key_configured": true,
  "client_ready": true,
  "message": "AI анализ активен и готов к работе"
}
```

❌ **Ключ не настроен:**
```json
{
  "available": false,
  "key_configured": false,
  "client_ready": false,
  "message": "OPENAI_API_KEY не настроен. Создайте файл backend/.env с ключом"
}
```

❌ **Библиотека не установлена:**
```json
{
  "available": false,
  "key_configured": false,
  "client_ready": false,
  "message": "Библиотека openai не установлена. Установите: pip install openai python-dotenv"
}
```

## Способ 2: Через мини-приложение (визуально)

1. Откройте мини-приложение в Telegram
2. Перейдите на вкладку **"Контакты"**
3. Найдите контакт с сообщениями
4. Если AI работает, вы увидите блок:
   ```
   🤖 AI анализ: [объяснение] (score: [0-100])
   ```

**Если блока нет:**
- AI не настроен или не работает
- У контакта нет текстовых сообщений для анализа

## Способ 3: Через командную строку

### Проверка файла .env:
```powershell
cd "C:\проект род контроль\telegram-sentinel\backend"
type .env
```

Должно быть:
```
OPENAI_API_KEY=sk-ваш-ключ-здесь
```

### Проверка через Python:
```powershell
cd "C:\проект род контроль\telegram-sentinel"
.\.venv\Scripts\python.exe -c "import os; from dotenv import load_dotenv; load_dotenv('backend/.env'); print('Key:', 'найден' if os.getenv('OPENAI_API_KEY') else 'не найден')"
```

## Способ 4: Тестовый запрос

Откройте в браузере:
```
http://localhost:8020/api/contacts
```

Найдите контакт с `last_message_text` и проверьте, есть ли в ответе поле:
```json
{
  "ai_analysis": {
    "score": 45,
    "explanation": "подозрительное сообщение",
    "source": "openai"
  }
}
```

## Что делать если не работает:

### 1. Ключ не настроен
- Создайте файл `backend/.env`
- Вставьте: `OPENAI_API_KEY=sk-ваш-ключ`
- Перезапустите сервер

### 2. Библиотека не установлена
```powershell
cd "C:\проект род контроль\telegram-sentinel"
.\.venv\Scripts\pip.exe install openai python-dotenv
```

### 3. Ключ неправильный
- Проверьте ключ на https://platform.openai.com/api-keys
- Убедитесь, что ключ начинается с `sk-`
- Проверьте баланс аккаунта OpenAI

### 4. Нет сообщений для анализа
- AI анализирует только текстовые сообщения
- Если у контакта нет `last_message_text`, анализ не выполнится

## Быстрая проверка через curl (если установлен):

```bash
curl http://localhost:8020/api/ai/status
```

## Логи сервера

При запуске сервера смотрите логи:
- ✅ `AI analyzer init error: ...` - ошибка инициализации
- ✅ `AI analysis error: ...` - ошибка при анализе сообщения

Если ошибок нет и ключ настроен - AI работает!

