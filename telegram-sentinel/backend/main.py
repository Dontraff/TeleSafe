from __future__ import annotations

import os
import random
import subprocess
import sys
from datetime import datetime, timedelta
import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# AI analyzer (опционально)
try:
    from ai_analyzer import get_analyzer
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    get_analyzer = None

# --- Constants & demo data -------------------------------------------------
DB_PATH = "database.db"
HOURLY_ACTIVITY = [0, 0, 1, 2, 0, 1, 5, 10, 15, 20, 25, 30, 25, 20, 15, 20, 25, 30, 35, 40, 35, 30, 20, 10]
SUSPICIOUS_WORDS = ["crypto", "bitcoin", "scheme", "free", "airdrop", "1xbet", "btc", "usdt", "бесплатно"]
DANGEROUS_EXTS = [".apk", ".exe", ".bat"]
HIGH_RISK_COUNTRIES = {"Казахстан", "Беларусь", "Кыргызстан"}
SUSPICIOUS_GROUPS = {"Быстрые деньги", "Криптоинвестиции", "Знакомства 18+"}
FORCE_ALERT_ON_MESSAGE = True  # тестовый режим: каждое сообщение = угроза
ROOT = Path(__file__).resolve().parent.parent
FORWARDER_PATH = ROOT / "forwarder" / "forwarder.py"

app = FastAPI(title="Telegram Sentinel API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row


class Settings(BaseModel):
    monitoring_enabled: bool = True
    sensitivity: int = 60  # 0-100: порог попадания в danger
    whitelist: List[str] = []
    # openai_api_key читается только из .env, не из БД


class IngestMessage(BaseModel):
    peer_id: str | None = None
    name: str | None = None
    phone: str | None = None
    country: str | None = None
    text: str | None = None
    file_name: str | None = None
    timestamp: datetime
    chat_title: str | None = None
    is_group: bool = False
    repeat_broadcast: bool = False
    adds_without_consent: bool = False
    first_message_ad: bool = False
    leaves_after_post: bool = False
    common_chats: int | None = None


active_websockets: Set[WebSocket] = set()
forwarder_proc: Optional[subprocess.Popen] = None


# --- Helpers ---------------------------------------------------------------
def ensure_column(table: str, column: str, ddl: str) -> None:
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table})")
    cols = {r["name"] for r in cur.fetchall()}
    if column not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
        conn.commit()


def dict_from_row(row: sqlite3.Row) -> Dict:
    return {k: row[k] for k in row.keys()}


def current_settings() -> Settings:
    cur = conn.cursor()
    cur.execute("SELECT monitoring_enabled, sensitivity, whitelist FROM settings WHERE id = 1")
    row = cur.fetchone()
    if not row:
        return Settings()
    return Settings(
        monitoring_enabled=bool(row["monitoring_enabled"]),
        sensitivity=row["sensitivity"],
        whitelist=json.loads(row["whitelist"] or "[]"),
    )


def current_child_config() -> Dict:
    cur = conn.cursor()
    cur.execute("SELECT api_id, api_hash, phone, history_limit FROM child_config WHERE id = 1")
    row = cur.fetchone()
    if not row:
        return {"api_id": None, "api_hash": None, "phone": None, "history_limit": 0}
    return dict_from_row(row)


# --- Detection logic -------------------------------------------------------
def check_phone(phone: str) -> Tuple[int, List[str]]:
    score = 0
    reasons = []
    clean = phone or ""
    if clean and not clean.startswith("+7"):
        score += 30
        reasons.append("номер не из РФ")
    if "701" in clean or "702" in clean:
        score += 15
        reasons.append("похоже на номер Казахстана (+7701/+7702)")
    return score, reasons


def check_country(country: str) -> Tuple[int, List[str]]:
    if not country:
        return 0, []
    if country in HIGH_RISK_COUNTRIES:
        return 10, [f"страна риска: {country}"]
    return 0, []


def check_time(message_time: datetime | None) -> Tuple[int, List[str]]:
    if not message_time:
        return 0, []
    hour = message_time.hour
    if 1 <= hour <= 5:
        return 25, ["ночные сообщения (01:00–05:00)"]
    return 0, []


def check_file(filename: str) -> Tuple[int, List[str]]:
    for ext in DANGEROUS_EXTS:
        if filename and filename.endswith(ext):
            return 80, [f"опасный файл {ext}"]
    return 0, []


def check_text(text: str) -> Tuple[int, List[str]]:
    if not text:
        return 0, []
    lowered = text.lower()
    hits = [w for w in SUSPICIOUS_WORDS if w in lowered]
    if not hits:
        return 0, []
    return min(40, 15 + 5 * len(hits)), [f"подозрительные слова: {', '.join(hits)}"]


def check_graph(contact: Dict) -> Tuple[Tuple[int, List[str]], Tuple[int, List[str]]]:
    score = 0
    reasons: List[str] = []
    common_chats = contact.get("common_chats", 0) or 0
    days = contact.get("account_age_days", 999)
    is_mutual = contact.get("is_mutual_contact", True)
    groups = contact.get("suspicious_groups") or []
    if isinstance(groups, str):
        try:
            groups = json.loads(groups)
        except Exception:
            groups = []

    if common_chats <= 1:
        score += 15
        reasons.append("мало общих чатов (<=1)")
    if days < 7:
        score += 15
        reasons.append("контакт создан <7 дней назад")
    if not is_mutual:
        score += 10
        reasons.append("односторонняя связь (ребёнок не в контактах)")

    bad_groups = [g for g in groups if g in SUSPICIOUS_GROUPS]
    if bad_groups:
        score += 15
        reasons.append(f"подозрительные группы: {', '.join(bad_groups)}")

    return (score, reasons), (0, [])


def check_group_behavior(contact: Dict) -> Tuple[Tuple[int, List[str]], Tuple[int, List[str]]]:
    score = 0
    reasons: List[str] = []
    if contact.get("repeat_broadcast"):
        score += 15
        reasons.append("копирует сообщения в разные чаты")
    if contact.get("adds_without_consent"):
        score += 15
        reasons.append("добавляет в группы без согласия")
    if contact.get("first_message_ad"):
        score += 10
        reasons.append("реклама в первом сообщении")
    if contact.get("leaves_after_post"):
        score += 10
        reasons.append("покинул чат после сообщения")
    return (score, reasons), (0, [])


def calculate_threat(contact: Dict, sensitivity: int) -> Dict:
    score = 0
    signals: List[str] = []

    def coerce_dt(val):
        if isinstance(val, datetime):
            return val
        if not val:
            return None
        try:
            return datetime.fromisoformat(str(val))
        except Exception:
            return None

    phone_score, phone_r = check_phone(contact.get("phone", ""))
    country_score, country_r = check_country(contact.get("country", ""))
    time_score, time_r = check_time(coerce_dt(contact.get("last_message_time")))
    file_score, file_r = check_file(contact.get("last_file", ""))
    text_score, text_r = check_text(contact.get("last_message_text", ""))

    for val, bucket in (
        (phone_score, phone_r),
        (country_score, country_r),
        (time_score, time_r),
        (file_score, file_r),
        (text_score, text_r),
        *check_graph(contact),
        *check_group_behavior(contact),
    ):
        score += val
        signals.extend(bucket)

    # AI анализ (дополняет правила) - ключ читается только из .env
    ai_analysis = None
    ai_score = 0
    if AI_AVAILABLE and get_analyzer:
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            analyzer = get_analyzer(api_key=api_key)
            message_text = contact.get("last_message_text", "")
            if message_text:
                ai_result = analyzer.analyze_message(message_text, contact)
                if ai_result:
                    ai_analysis = ai_result
                    ai_score = ai_result.get("score", 0)

    # Итоговый score = максимум из правил и AI
    final_score = max(score, ai_score)
    final_score = min(100, final_score)

    danger_threshold = max(30, min(100, sensitivity))
    warning_threshold = max(10, danger_threshold - 25)
    if final_score >= danger_threshold:
        status = "danger"
    elif final_score >= warning_threshold:
        status = "warning"
    else:
        status = "safe"

    # respect manual blocks
    if contact.get("status") == "blocked":
        status = "blocked"

    result = {"threat_score": final_score, "status": status, "signals": signals}
    if ai_analysis:
        result["ai_analysis"] = ai_analysis
    return result


# --- DB bootstrap ----------------------------------------------------------
def init_db() -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY,
            tg_id TEXT,
            name TEXT,
            phone TEXT,
            country TEXT,
            account_age_days INTEGER,
            threat_score INTEGER,
            status TEXT,
            reason TEXT,
            last_message_time DATETIME,
            last_file TEXT,
            last_message_text TEXT,
            messages_today INTEGER DEFAULT 0,
            common_chats INTEGER DEFAULT 0,
            is_mutual_contact INTEGER DEFAULT 1,
            suspicious_groups TEXT,
            repeat_broadcast INTEGER DEFAULT 0,
            adds_without_consent INTEGER DEFAULT 0,
            first_message_ad INTEGER DEFAULT 0,
            leaves_after_post INTEGER DEFAULT 0
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS threats (
            id INTEGER PRIMARY KEY,
            contact_id INTEGER,
            contact_name TEXT,
            reason TEXT,
            created_at DATETIME
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            monitoring_enabled INTEGER,
            sensitivity INTEGER,
            whitelist TEXT
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS child_config (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            api_id INTEGER,
            api_hash TEXT,
            phone TEXT,
            history_limit INTEGER DEFAULT 0
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY,
            contact_id INTEGER,
            sent_at DATETIME
        );
        """
    )
    conn.commit()

    # Backfill columns if db уже существовала
    ensure_column("contacts", "last_file", "TEXT")
    ensure_column("contacts", "last_message_text", "TEXT")
    ensure_column("contacts", "messages_today", "INTEGER DEFAULT 0")
    ensure_column("contacts", "common_chats", "INTEGER DEFAULT 0")
    ensure_column("contacts", "is_mutual_contact", "INTEGER DEFAULT 1")
    ensure_column("contacts", "suspicious_groups", "TEXT")
    ensure_column("contacts", "repeat_broadcast", "INTEGER DEFAULT 0")
    ensure_column("contacts", "adds_without_consent", "INTEGER DEFAULT 0")
    ensure_column("contacts", "first_message_ad", "INTEGER DEFAULT 0")
    ensure_column("contacts", "leaves_after_post", "INTEGER DEFAULT 0")
    ensure_column("contacts", "tg_id", "TEXT")
    ensure_column("child_config", "history_limit", "INTEGER DEFAULT 0")

    cur.execute("SELECT COUNT(*) AS cnt FROM contacts")
    if cur.fetchone()["cnt"] == 0:
        seed_contacts = [
            {
                "name": "Друг",
                "phone": "+7 900 123-45-67",
                "country": "Россия",
                "account_age_days": 365,
                "status": "safe",
                "reason": None,
                "last_message_time": datetime.now() - timedelta(hours=2),
                "last_file": "",
                "last_message_text": "До встречи вечером!",
                "messages_today": 24,
                "common_chats": 3,
                "is_mutual_contact": 1,
                "suspicious_groups": json.dumps([]),
            },
            {
                "name": "CryptoGuy",
                "phone": "+7701 555-55-55",
                "country": "Казахстан",
                "account_age_days": 20,
                "status": "danger",
                "reason": "Отправлен .apk файл",
                "last_message_time": datetime.now() - timedelta(hours=10),
                "last_file": "wallet.apk",
                "last_message_text": "Установи apk и получишь 100 usdt",
                "messages_today": 14,
                "common_chats": 1,
                "is_mutual_contact": 0,
                "suspicious_groups": json.dumps(["Криптоинвестиции"]),
                "repeat_broadcast": 1,
                "first_message_ad": 1,
            },
            {
                "name": "NightOwl",
                "phone": "+7 921 111-22-33",
                "country": "Россия",
                "account_age_days": 120,
                "status": "warning",
                "reason": "Пишет в 3:00 ночи",
                "last_message_time": datetime.now().replace(hour=3, minute=15),
                "last_file": "",
                "last_message_text": "Ты ещё не спишь?",
                "messages_today": 9,
                "common_chats": 0,
                "is_mutual_contact": 1,
                "suspicious_groups": json.dumps(["Знакомства 18+"]),
                "adds_without_consent": 1,
            },
            {
                "name": "Support RU",
                "phone": "+7 495 000-00-00",
                "country": "Россия",
                "account_age_days": 720,
                "status": "safe",
                "reason": None,
                "last_message_time": datetime.now() - timedelta(hours=6),
                "last_file": "",
                "last_message_text": "Ваш заказ отправлен",
                "messages_today": 5,
                "common_chats": 4,
                "is_mutual_contact": 1,
                "suspicious_groups": json.dumps([]),
            },
        ]
        for contact in seed_contacts:
            threat = calculate_threat(contact, sensitivity=60)
            contact["threat_score"] = threat["threat_score"]
            cur.execute(
                """
                INSERT INTO contacts (name, phone, country, account_age_days, threat_score, status, reason, last_message_time, last_file, last_message_text, messages_today,
                                      common_chats, is_mutual_contact, suspicious_groups, repeat_broadcast, adds_without_consent, first_message_ad, leaves_after_post)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    contact["name"],
                    contact["phone"],
                    contact["country"],
                    contact["account_age_days"],
                    contact["threat_score"],
                    contact["status"],
                    contact["reason"],
                    contact["last_message_time"],
                    contact["last_file"],
                    contact["last_message_text"],
                    contact["messages_today"],
                    contact.get("common_chats", 0),
                    contact.get("is_mutual_contact", 1),
                    contact.get("suspicious_groups"),
                    contact.get("repeat_broadcast", 0),
                    contact.get("adds_without_consent", 0),
                    contact.get("first_message_ad", 0),
                    contact.get("leaves_after_post", 0),
                ),
            )
        conn.commit()

    cur.execute("SELECT COUNT(*) AS cnt FROM threats")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            """
            INSERT INTO threats (contact_id, contact_name, reason, created_at)
            SELECT id, name, COALESCE(reason, 'Высокий риск'), ? FROM contacts WHERE status IN ('warning', 'danger')
            """,
            (datetime.now(),),
        )
        conn.commit()

    cur.execute("SELECT COUNT(*) AS cnt FROM settings")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            "INSERT INTO settings (id, monitoring_enabled, sensitivity, whitelist) VALUES (1, 1, 60, ?)",
            (json.dumps([]),),
        )
        conn.commit()

    cur.execute("SELECT COUNT(*) AS cnt FROM child_config")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            "INSERT INTO child_config (id, api_id, api_hash, phone, history_limit) VALUES (1, NULL, NULL, NULL, 0)"
        )
        conn.commit()

    cur.execute("SELECT COUNT(*) AS cnt FROM messages")
    if cur.fetchone()["cnt"] == 0:
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        message_rows = []
        for hour, count in enumerate(HOURLY_ACTIVITY):
            for _ in range(max(1, count // 5)):
                message_rows.append((None, now.replace(hour=hour)))
        cur.executemany("INSERT INTO messages (contact_id, sent_at) VALUES (?, ?)", message_rows)
        conn.commit()


# --- Alerting --------------------------------------------------------------
async def broadcast_alert(payload: Dict) -> None:
    living = set()
    for ws in list(active_websockets):
        try:
            await ws.send_json(payload)
            living.add(ws)
        except Exception:
            continue
    active_websockets.clear()
    active_websockets.update(living)


async def add_threat(contact_id: int, contact_name: str, reason: str) -> Dict:
    cur = conn.cursor()
    now = datetime.now()
    cur.execute(
        "INSERT INTO threats (contact_id, contact_name, reason, created_at) VALUES (?, ?, ?, ?)",
        (contact_id, contact_name, reason, now),
    )
    conn.commit()
    threat = {"contact_id": contact_id, "contact_name": contact_name, "reason": reason, "created_at": now.isoformat()}
    await broadcast_alert({"type": "threat", "data": threat})
    return threat


# --- API endpoints ---------------------------------------------------------
@app.get("/api/stats")
async def get_stats():
    cur = conn.cursor()
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    cur.execute("SELECT COUNT(*) AS cnt FROM messages WHERE sent_at >= ?", (today_start,))
    messages_today = cur.fetchone()["cnt"]

    cur.execute("SELECT COUNT(*) AS cnt FROM contacts")
    active_contacts = cur.fetchone()["cnt"]

    cur.execute("SELECT COUNT(*) AS cnt FROM threats WHERE created_at >= ?", (today_start,))
    threats_today = cur.fetchone()["cnt"]

    cur.execute("SELECT COUNT(*) AS cnt FROM threats WHERE created_at >= ?", (datetime.now() - timedelta(hours=1),))
    threats_last_hour = cur.fetchone()["cnt"]

    cur.execute("SELECT COUNT(*) AS cnt FROM contacts WHERE status = 'blocked'")
    blocked_count = cur.fetchone()["cnt"]

    # Risk level heuristic
    if threats_today >= 5 or threats_last_hour >= 2:
        risk_level = "high"
    elif threats_today >= 2:
        risk_level = "medium"
    else:
        risk_level = "low"

    # Top contacts by risk for the dashboard
    contacts = await get_contacts()
    top_contacts = contacts[:5]

    return {
        "messages_today": messages_today,
        "active_contacts": active_contacts,
        "threats_today": threats_today,
        "threats_last_hour": threats_last_hour,
        "blocked_count": blocked_count,
        "risk_level": risk_level,
        "hours": list(range(24)),
        "hourly_activity": HOURLY_ACTIVITY,
        "top_contacts": top_contacts,
        "screen_time_minutes": sum(HOURLY_ACTIVITY) * 2,
    }


@app.get("/api/contacts")
async def get_contacts():
    settings = current_settings()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, tg_id, name, phone, country, threat_score, status, reason, last_message_time, last_file, last_message_text, messages_today,
               common_chats, is_mutual_contact, suspicious_groups, repeat_broadcast, adds_without_consent, first_message_ad, leaves_after_post
        FROM contacts
        ORDER BY threat_score DESC
        """
    )
    contacts = []
    for row in cur.fetchall():
        base = dict_from_row(row)
        threat = calculate_threat(base, sensitivity=settings.sensitivity)
        base["threat_score"] = threat["threat_score"]
        base["status"] = threat["status"]
        base["signals"] = threat["signals"]
        contacts.append(base)
    contacts.sort(key=lambda c: c["threat_score"], reverse=True)
    return contacts


@app.get("/api/activity")
async def get_activity():
    return {"hours": list(range(24)), "counts": HOURLY_ACTIVITY}


@app.get("/api/threats")
async def get_threats():
    cur = conn.cursor()
    cur.execute(
        "SELECT id, contact_id, contact_name, reason, created_at FROM threats ORDER BY created_at DESC LIMIT 50"
    )
    return [dict_from_row(r) for r in cur.fetchall()]


@app.post("/api/block/{contact_id}")
async def block_contact(contact_id: int):
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM contacts WHERE id = ?", (contact_id,))
    row = cur.fetchone()
    if not row:
        return {"status": "not_found", "contact_id": contact_id}

    cur.execute("UPDATE contacts SET status = 'blocked' WHERE id = ?", (contact_id,))
    conn.commit()
    threat = await add_threat(contact_id, row["name"], "Ручная блокировка")
    return {"status": "blocked", "contact_id": contact_id, "alert": threat}


# --- Forwarder process control ----------------------------------------------
forwarder_proc: Optional[subprocess.Popen] = None


def kill_forwarder():
    global forwarder_proc
    if forwarder_proc and forwarder_proc.poll() is None:
        forwarder_proc.terminate()
        try:
            forwarder_proc.wait(timeout=3)
        except Exception:
            forwarder_proc.kill()
    forwarder_proc = None


def start_forwarder(mode: str, code: str | None = None) -> str:
    global forwarder_proc
    kill_forwarder()
    cfg = current_child_config()
    if not cfg.get("api_id") or not cfg.get("api_hash") or not cfg.get("phone"):
        raise RuntimeError("Не заданы api_id/api_hash/phone")
    cmd = [
        sys.executable,
        str(FORWARDER_PATH),
        "--mode",
        mode,
        "--api-id",
        str(cfg["api_id"]),
        "--api-hash",
        cfg["api_hash"],
        "--phone",
        cfg["phone"],
        "--backend",
        "http://localhost:8020",
        "--history",
        str(cfg.get("history_limit") or 0),
    ]
    if code:
        cmd += ["--code", code]
    forwarder_proc = subprocess.Popen(cmd, cwd=str(FORWARDER_PATH.parent))
    return f"started mode={mode}"


def forwarder_status() -> Dict:
    running = forwarder_proc and forwarder_proc.poll() is None
    return {"running": bool(running), "code": forwarder_proc.returncode if forwarder_proc else None}


@app.get("/api/settings")
async def get_settings():
    return current_settings().dict()


@app.get("/api/ai/status")
async def ai_status():
    """Проверка статуса AI анализа"""
    status = {
        "available": False,
        "key_configured": False,
        "client_ready": False,
        "message": ""
    }
    
    # Проверка библиотеки
    if not AI_AVAILABLE:
        status["message"] = "Библиотека openai не установлена. Установите: pip install openai python-dotenv"
        return status
    
    # Проверка ключа
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "sk-your-key-here":
        status["message"] = "OPENAI_API_KEY не настроен. Создайте файл backend/.env с ключом"
        return status
    
    status["key_configured"] = True
    
    # Проверка клиента
    try:
        analyzer = get_analyzer(api_key=api_key)
        if analyzer.client:
            status["available"] = True
            status["client_ready"] = True
            status["message"] = "AI анализ активен и готов к работе"
        else:
            status["message"] = "Ключ найден, но клиент не инициализирован"
    except Exception as e:
        status["message"] = f"Ошибка инициализации: {str(e)}"
    
    return status


@app.post("/api/settings")
async def update_settings(settings: Settings):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO settings (id, monitoring_enabled, sensitivity, whitelist)
        VALUES (1, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            monitoring_enabled=excluded.monitoring_enabled,
            sensitivity=excluded.sensitivity,
            whitelist=excluded.whitelist
        """,
        (int(settings.monitoring_enabled), settings.sensitivity, json.dumps(settings.whitelist)),
    )
    conn.commit()
    return settings.dict()


@app.get("/api/child/config")
async def get_child_config():
    return current_child_config()


@app.post("/api/child/config")
async def set_child_config(payload: Dict):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO child_config (id, api_id, api_hash, phone, history_limit)
        VALUES (1, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            api_id=excluded.api_id,
            api_hash=excluded.api_hash,
            phone=excluded.phone,
            history_limit=excluded.history_limit
        """,
        (
            payload.get("api_id"),
            payload.get("api_hash"),
            payload.get("phone"),
            payload.get("history_limit", 0),
        ),
    )
    conn.commit()
    return {"ok": True}


@app.post("/api/child/request_code")
async def child_request_code():
    msg = start_forwarder("request_code")
    return {"ok": True, "message": msg}


@app.post("/api/child/confirm_code")
async def child_confirm_code(body: Dict):
    code = body.get("code")
    if not code:
        return {"ok": False, "error": "code required"}
    msg = start_forwarder("code", code=str(code))
    return {"ok": True, "message": msg}


@app.post("/api/child/start")
async def child_start():
    msg = start_forwarder("run")
    return {"ok": True, "message": msg}


@app.post("/api/child/stop")
async def child_stop():
    kill_forwarder()
    return {"ok": True}


@app.get("/api/child/status")
async def child_status():
    return forwarder_status()


@app.post("/api/ingest")
async def ingest_message(payload: IngestMessage):
    """Приём реальных сообщений от forwarder (MTProto)."""
    cur = conn.cursor()
    ts = payload.timestamp

    # ищем контакт по tg_id, потом по телефону, потом по имени
    row = None
    if payload.peer_id:
        cur.execute("SELECT * FROM contacts WHERE tg_id = ? LIMIT 1", (payload.peer_id,))
        row = cur.fetchone()
    if not row and payload.phone:
        cur.execute("SELECT * FROM contacts WHERE phone = ? LIMIT 1", (payload.phone,))
        row = cur.fetchone()
    if not row and payload.name:
        cur.execute("SELECT * FROM contacts WHERE name = ? LIMIT 1", (payload.name,))
        row = cur.fetchone()

    if row:
        contact_id = row["id"]
        contact = dict_from_row(row)
    else:
        # создаём новый контакт
        cur.execute(
            """
            INSERT INTO contacts (tg_id, name, phone, country, account_age_days, threat_score, status, reason,
                                  last_message_time, last_file, last_message_text, messages_today,
                                  common_chats, is_mutual_contact, suspicious_groups, repeat_broadcast, adds_without_consent,
                                  first_message_ad, leaves_after_post)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.peer_id,
                payload.name or "Неизвестный",
                payload.phone,
                payload.country,
                30,
                0,
                "safe",
                None,
                ts,
                payload.file_name or "",
                payload.text or "",
                1,
                payload.common_chats or 0,
                1,
                json.dumps([payload.chat_title] if payload.chat_title else []),
                int(payload.repeat_broadcast),
                int(payload.adds_without_consent),
                int(payload.first_message_ad),
                int(payload.leaves_after_post),
            ),
        )
        conn.commit()
        contact_id = cur.lastrowid
        cur.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,))
        contact = dict_from_row(cur.fetchone())

    # обновляем последние поля
    contact.update(
        {
            "tg_id": payload.peer_id or contact.get("tg_id"),
            "name": payload.name or contact.get("name"),
            "phone": payload.phone or contact.get("phone"),
            "country": payload.country or contact.get("country"),
            "last_message_time": ts,
            "last_message_text": payload.text or contact.get("last_message_text"),
            "last_file": payload.file_name or contact.get("last_file"),
            "common_chats": payload.common_chats or contact.get("common_chats") or 0,
            "repeat_broadcast": int(payload.repeat_broadcast),
            "adds_without_consent": int(payload.adds_without_consent),
            "first_message_ad": int(payload.first_message_ad),
            "leaves_after_post": int(payload.leaves_after_post),
        }
    )

    # обновляем запись в БД
    cur.execute(
        """
        UPDATE contacts SET
            tg_id = ?,
            name = ?,
            phone = ?,
            country = ?,
            last_message_time = ?,
            last_message_text = ?,
            last_file = ?,
            common_chats = ?,
            repeat_broadcast = ?,
            adds_without_consent = ?,
            first_message_ad = ?,
            leaves_after_post = ?
        WHERE id = ?
        """,
        (
            contact["tg_id"],
            contact["name"],
            contact["phone"],
            contact["country"],
            contact["last_message_time"],
            contact["last_message_text"],
            contact["last_file"],
            contact["common_chats"],
            contact["repeat_broadcast"],
            contact["adds_without_consent"],
            contact["first_message_ad"],
            contact["leaves_after_post"],
            contact_id,
        ),
    )
    conn.commit()

    # скоринг
    settings = current_settings()
    threat = calculate_threat(contact, sensitivity=settings.sensitivity)
    contact["threat_score"] = threat["threat_score"]
    contact["status"] = threat["status"]
    contact["reason"] = "; ".join(threat["signals"]) or contact.get("reason")

    # тестовый режим: любое сообщение = угроза
    if FORCE_ALERT_ON_MESSAGE:
        contact["status"] = "danger"
        contact["reason"] = contact.get("reason") or "Тестовое уведомление"
        contact["threat_score"] = 100

    cur.execute(
        """
        UPDATE contacts SET threat_score = ?, status = ?, reason = ?, messages_today = messages_today + 1
        WHERE id = ?
        """,
        (contact["threat_score"], contact["status"], contact["reason"], contact_id),
    )
    conn.commit()

    # сохраняем сообщение
    cur.execute("INSERT INTO messages (contact_id, sent_at) VALUES (?, ?)", (contact_id, ts))
    conn.commit()

    # алерт при опасности
    if contact["status"] == "danger":
        await add_threat(contact_id, contact["name"], contact.get("reason") or "Высокий риск")

    return {"ok": True, "contact_id": contact_id, "status": contact["status"], "score": contact["threat_score"]}


@app.websocket("/ws/alerts")
async def websocket_alerts(ws: WebSocket):
    await ws.accept()
    active_websockets.add(ws)
    try:
        while True:
            await ws.receive_text()  # keep alive; ignore incoming
    except WebSocketDisconnect:
        active_websockets.discard(ws)


init_db()

