"""Быстрое обновление номера телефона в БД"""
import sqlite3
import sys
from pathlib import Path

# Определяем путь к БД
script_dir = Path(__file__).parent
db_path = script_dir / "database.db"

phone = sys.argv[1] if len(sys.argv) > 1 else "+79001010970"

try:
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    
    # Проверяем существование записи
    cur.execute("SELECT COUNT(*) FROM child_config WHERE id = 1")
    if cur.fetchone()[0] == 0:
        # Создаем запись если её нет
        cur.execute(
            "INSERT INTO child_config (id, phone, api_id, api_hash, history_limit, session_string) VALUES (1, ?, NULL, NULL, 0, NULL)",
            (phone,)
        )
    else:
        cur.execute("UPDATE child_config SET phone = ? WHERE id = 1", (phone,))
    
    conn.commit()
    conn.close()
    print(f"✅ Номер телефона обновлен: {phone}")
except Exception as e:
    print(f"❌ Ошибка: {e}")
    sys.exit(1)

