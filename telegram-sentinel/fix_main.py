#!/usr/bin/env python3
"""
Скрипт для восстановления main.py из backend/main.py с исправлениями
"""
import shutil
from pathlib import Path

root = Path(__file__).parent
backend_main = root / "backend" / "main.py"
main_py = root / "main.py"

# Копируем файл
print(f"Копирую {backend_main} → {main_py}")
shutil.copy(backend_main, main_py)

# Читаем содержимое
with open(main_py, 'r', encoding='utf-8') as f:
    content = f.read()

# Исправление 1: ROOT (для корневого файла)
content = content.replace(
    'ROOT = Path(__file__).resolve().parent.parent',
    'ROOT = Path(__file__).resolve().parent'
)

# Исправление 2: Добавляем session_string в child_config
content = content.replace(
    'CREATE TABLE IF NOT EXISTS child_config (\n            id INTEGER PRIMARY KEY CHECK (id = 1),\n            api_id INTEGER,\n            api_hash TEXT,\n            phone TEXT,\n            history_limit INTEGER DEFAULT 0\n        );',
    'CREATE TABLE IF NOT EXISTS child_config (\n            id INTEGER PRIMARY KEY CHECK (id = 1),\n            api_id INTEGER,\n            api_hash TEXT,\n            phone TEXT,\n            history_limit INTEGER DEFAULT 0,\n            session_string TEXT\n        );'
)

# Исправление 3: Обновляем current_child_config для поддержки session_string
content = content.replace(
    'def current_child_config() -> Dict:\n    cur = conn.cursor()\n    cur.execute("SELECT api_id, api_hash, phone, history_limit FROM child_config WHERE id = 1")',
    'def current_child_config() -> Dict:\n    cur = conn.cursor()\n    cur.execute("SELECT api_id, api_hash, phone, history_limit, session_string FROM child_config WHERE id = 1")'
)

content = content.replace(
    '        return {"api_id": None, "api_hash": None, "phone": None, "history_limit": 0}',
    '        return {"api_id": None, "api_hash": None, "phone": None, "history_limit": 0, "session_string": None}'
)

# Исправление 4: Добавляем ensure_column для session_string
if 'ensure_column("child_config", "history_limit", "INTEGER DEFAULT 0")' in content:
    content = content.replace(
        'ensure_column("child_config", "history_limit", "INTEGER DEFAULT 0")',
        'ensure_column("child_config", "history_limit", "INTEGER DEFAULT 0")\n    ensure_column("child_config", "session_string", "TEXT")'
    )

# Исправление 5: Обновляем set_child_config для поддержки session_string
content = content.replace(
    """        INSERT INTO child_config (id, api_id, api_hash, phone, history_limit)
        VALUES (1, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            api_id=excluded.api_id,
            api_hash=excluded.api_hash,
            phone=excluded.phone,
            history_limit=excluded.history_limit
        """,
    """        INSERT INTO child_config (id, api_id, api_hash, phone, history_limit, session_string)
        VALUES (1, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            api_id=excluded.api_id,
            api_hash=excluded.api_hash,
            phone=excluded.phone,
            history_limit=excluded.history_limit,
            session_string=excluded.session_string
        """
)

content = content.replace(
    """        (
            payload.get("api_id"),
            payload.get("api_hash"),
            payload.get("phone"),
            payload.get("history_limit", 0),
        ),""",
    """        (
            payload.get("api_id"),
            payload.get("api_hash"),
            payload.get("phone"),
            payload.get("history_limit", 0),
            payload.get("session_string"),
        ),"""
)

# Исправление 6: Добавляем эндпоинт auto_register перед последней строкой
auto_register_endpoint = '''

@app.post("/api/child/auto_register")
async def auto_register_app(payload: Dict):
    """
    Автоматическая регистрация приложения в Telegram через my.telegram.org
    """
    try:
        phone = payload.get("phone")
        code = payload.get("code")
        app_title = payload.get("app_title", "Telegram Sentinel")
        app_shortname = payload.get("app_shortname", "telesafe")
        
        if not phone or not code:
            return {"ok": False, "error": "Требуются phone и code"}
        
        # Импортируем модуль регистрации
        import sys
        sys.path.insert(0, str(ROOT / "session_system"))
        from auto_api_registration import AutoApiRegistration
        
        async with AutoApiRegistration() as reg:
            credentials = await reg.auto_register(phone, code, app_title, app_shortname)
            
            if credentials:
                # Автоматически сохраняем в БД
                cur = conn.cursor()
                cur.execute(
                    """
                    INSERT INTO child_config (id, api_id, api_hash, phone)
                    VALUES (1, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        api_id=excluded.api_id,
                        api_hash=excluded.api_hash,
                        phone=excluded.phone
                    """,
                    (credentials['api_id'], credentials['api_hash'], phone),
                )
                conn.commit()
                
                return {
                    "ok": True,
                    "api_id": credentials['api_id'],
                    "api_hash": credentials['api_hash'],
                    "message": "Приложение успешно зарегистрировано"
                }
            else:
                return {"ok": False, "error": "Не удалось создать приложение"}
                
    except Exception as e:
        import logging
        logging.exception(f"Ошибка автоматической регистрации: {e}")
        return {"ok": False, "error": str(e)}


'''

# Добавляем эндпоинт перед init_db()
if '@app.get("/api/child/status")' in content:
    content = content.replace(
        '@app.get("/api/child/status")\nasync def child_status():\n    return forwarder_status()\n\n\n@app.post("/api/ingest")',
        f'@app.get("/api/child/status")\nasync def child_status():\n    return forwarder_status(){auto_register_endpoint}\n\n@app.post("/api/ingest")'
    )

# Исправление 7: Добавляем блок запуска uvicorn в конце
if 'init_db()' in content and 'if __name__' not in content:
    content += '''

if __name__ == "__main__":
    import uvicorn
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    logger.info("🚀 Запуск Telegram Sentinel API сервера...")
    logger.info("🌐 API: http://localhost:8020")
    uvicorn.run(app, host="0.0.0.0", port=8020, log_level="info")
'''

# Сохраняем
with open(main_py, 'w', encoding='utf-8') as f:
    f.write(content)

print(f"✅ Файл {main_py} восстановлен и исправлен!")
print("Изменения:")
print("  - Исправлен ROOT путь")
print("  - Добавлена поддержка session_string")
print("  - Добавлен эндпоинт /api/child/auto_register")
print("  - Добавлен блок запуска uvicorn")

