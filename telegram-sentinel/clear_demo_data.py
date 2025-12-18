"""
Скрипт для очистки демо данных из базы данных
Удаляет демо контакты, демо угрозы и разблокирует всех
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "database.db"

if not DB_PATH.exists():
    print("База данных не найдена!")
    exit(1)

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

print("Очистка демо данных...")

# Удаляем демо контакты
cur.execute("DELETE FROM contacts WHERE name IN ('Друг', 'CryptoGuy', 'NightOwl')")
deleted_contacts = cur.rowcount
print(f"  Удалено демо контактов: {deleted_contacts}")

# Удаляем угрозы от демо контактов
cur.execute("DELETE FROM threats WHERE contact_name IN ('Друг', 'CryptoGuy', 'NightOwl')")
deleted_threats = cur.rowcount
print(f"  Удалено демо угроз: {deleted_threats}")

# Разблокируем всех
cur.execute("UPDATE contacts SET status = 'safe' WHERE status = 'blocked'")
unblocked = cur.rowcount
print(f"  Разблокировано контактов: {unblocked}")

# Удаляем сообщения от демо контактов
cur.execute("""
    DELETE FROM messages 
    WHERE contact_id IN (
        SELECT id FROM contacts WHERE name IN ('Друг', 'CryptoGuy', 'NightOwl')
    )
""")
deleted_messages = cur.rowcount
print(f"  Удалено сообщений: {deleted_messages}")

conn.commit()
conn.close()

print("\n✓ Очистка завершена!")
print("  Прошлые угрозы (не демо) сохранены в истории")

