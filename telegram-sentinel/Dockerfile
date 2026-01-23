FROM python:3.11-slim

WORKDIR /app

# Скопируем только нужное для backend
COPY telegram-sentinel /app/telegram-sentinel

WORKDIR /app/telegram-sentinel/backend

# Установка зависимостей
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# На всякий случай добавим путь к корню проекта
ENV PYTHONPATH=/app/telegram-sentinel

EXPOSE 8020

# Запуск через main.py, чтобы не упираться в импорт модулей с нестандартным именем папки
CMD ["python", "main.py"]

