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

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import httpx
import jwt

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
ROOT = Path(__file__).resolve().parent
FORWARDER_PATH = ROOT / "forwarder" / "forwarder.py"

# Настройки для проверки подписки
LANDING_API_URL = os.getenv("LANDING_API_URL", "http://localhost:5000/api")
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-key")
security = HTTPBearer(auto_error=False)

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
    cur.execute("SELECT api_id, api_hash, phone, history_limit, session_string FROM child_config WHERE id = 1")
    row = cur.fetchone()
    if not row:
        return {"api_id": None, "api_hash": None, "phone": None, "history_limit": 0, "session_string": None}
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


def calculate_threat(contact: Dict, sensitivity: int, file_analysis: Optional[Dict] = None) -> Dict:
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
    file_analysis = None
    file_score = 0
    
    if AI_AVAILABLE and get_analyzer:
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            analyzer = get_analyzer(api_key=api_key)
            
            # Анализ текста сообщения
            message_text = contact.get("last_message_text", "")
            if message_text:
                ai_result = analyzer.analyze_message(message_text, contact)
                if ai_result:
                    ai_analysis = ai_result
                    ai_score = ai_result.get("score", 0)
            
            # Анализ файла (если есть)
            file_name = contact.get("last_file", "")
            if file_name:
                file_result = analyzer.analyze_file(file_name)
                if file_result:
                    file_analysis = file_result
                    file_score = file_result.get("score", 0)
                    # Добавляем сигнал о файле
                    if file_score >= 50:
                        signals.append(f"Опасный файл: {file_result.get('explanation', '')}")

    # Итоговый score = максимум из правил, AI текста и AI файла
    final_score = max(score, ai_score, file_score)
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
    if file_analysis:
        result["file_analysis"] = file_analysis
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
            history_limit INTEGER DEFAULT 0,
            session_string TEXT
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
    
    # Таблицы для родительского контроля
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS parent_control_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_device_id TEXT UNIQUE NOT NULL,
            parent_device_id TEXT,
            age_profile TEXT DEFAULT 'teenager',
            daily_time_limit INTEGER DEFAULT 300,
            bedtime_start TEXT DEFAULT '21:00',
            bedtime_end TEXT DEFAULT '07:00',
            web_filter_enabled INTEGER DEFAULT 0,
            app_blocking_enabled INTEGER DEFAULT 0,
            location_tracking_enabled INTEGER DEFAULT 1,
            telegram_monitoring_enabled INTEGER DEFAULT 1,
            sleep_time_enabled INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS location_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_device_id TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            accuracy REAL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            address TEXT
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS app_usage_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_device_id TEXT NOT NULL,
            package_name TEXT NOT NULL,
            app_name TEXT,
            usage_time INTEGER NOT NULL,
            date DATE NOT NULL,
            UNIQUE(child_device_id, package_name, date)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_device_id TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            message TEXT NOT NULL,
            severity TEXT DEFAULT 'medium',
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            read INTEGER DEFAULT 0,
            metadata TEXT
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS time_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_device_id TEXT NOT NULL,
            requested_minutes INTEGER NOT NULL,
            reason TEXT,
            status TEXT DEFAULT 'pending',
            granted_minutes INTEGER,
            parent_response TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            responded_at TIMESTAMP
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS blocked_apps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_device_id TEXT NOT NULL,
            package_name TEXT NOT NULL,
            UNIQUE(child_device_id, package_name)
        );
        """
    )
    
    # Индексы для оптимизации
    cur.execute("CREATE INDEX IF NOT EXISTS idx_location_history_child_timestamp ON location_history(child_device_id, timestamp);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_app_usage_child_date ON app_usage_reports(child_device_id, date);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_alerts_child_read ON alerts(child_device_id, read);")
    
    conn.commit()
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
    ensure_column("child_config", "session_string", "TEXT")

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
        INSERT INTO child_config (id, api_id, api_hash, phone, history_limit, session_string)
        VALUES (1, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            api_id=excluded.api_id,
            api_hash=excluded.api_hash,
            phone=excluded.phone,
            history_limit=excluded.history_limit,
            session_string=excluded.session_string
        """,
        (
            payload.get("api_id"),
            payload.get("api_hash"),
            payload.get("phone"),
            payload.get("history_limit", 0),
            payload.get("session_string"),
        ),
    )
    conn.commit()
    return {"ok": True}


@app.post("/api/child/request_code")
async def child_request_code():
    msg = start_forwarder("request_code")
    return {"ok": True, "message": msg}


# ========== API для родительского контроля ==========

@app.get("/api/parent-control/settings")
async def get_parent_control_settings(
    child_device_id: str,
    features: Dict = Depends(require_feature("parent_control"))
):
    """Получить настройки родительского контроля"""
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM parent_control_settings WHERE child_device_id = ?",
        (child_device_id,)
    )
    row = cur.fetchone()
    
    if not row:
        default_settings = {
            "child_device_id": child_device_id,
            "age_profile": "teenager",
            "daily_time_limit": 300,
            "bedtime_start": "21:00",
            "bedtime_end": "07:00",
            "web_filter_enabled": False,
            "app_blocking_enabled": False,
            "location_tracking_enabled": True,
            "telegram_monitoring_enabled": True,
            "sleep_time_enabled": True,
            "blocked_apps": [],
            "time_limits": []
        }
        return {"ok": True, "settings": default_settings}
    
    settings = dict_from_row(row)
    
    # Получаем заблокированные приложения
    cur.execute(
        "SELECT package_name FROM blocked_apps WHERE child_device_id = ?",
        (child_device_id,)
    )
    blocked_apps = [r[0] for r in cur.fetchall()]
    settings["blocked_apps"] = blocked_apps
    
    # Убеждаемся что sleep_time_enabled есть
    if "sleep_time_enabled" not in settings:
        settings["sleep_time_enabled"] = True
    
    return {"ok": True, "settings": settings}


@app.post("/api/parent-control/settings")
async def update_parent_control_settings(
    payload: Dict,
    features: Dict = Depends(require_feature("parent_control"))
):
    """Обновить настройки родительского контроля"""
    cur = conn.cursor()
    
    child_device_id = payload.get("child_device_id")
    if not child_device_id:
        return {"ok": False, "error": "child_device_id required"}
    
    # Получаем текущие настройки для сохранения значений по умолчанию
    cur.execute("SELECT * FROM parent_control_settings WHERE child_device_id = ?", (child_device_id,))
    existing = cur.fetchone()
    
    bedtime_start = payload.get("bedtime_start")
    bedtime_end = payload.get("bedtime_end")
    
    # Если время сна не указано, используем существующее или по умолчанию
    if not bedtime_start and existing:
        bedtime_start = existing["bedtime_start"] if existing else "21:00"
    if not bedtime_end and existing:
        bedtime_end = existing["bedtime_end"] if existing else "07:00"
    
    cur.execute(
        """
        INSERT INTO parent_control_settings 
        (child_device_id, age_profile, daily_time_limit, bedtime_start, bedtime_end,
         web_filter_enabled, app_blocking_enabled, location_tracking_enabled,
         telegram_monitoring_enabled, sleep_time_enabled, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(child_device_id) DO UPDATE SET
            age_profile=excluded.age_profile,
            daily_time_limit=excluded.daily_time_limit,
            bedtime_start=excluded.bedtime_start,
            bedtime_end=excluded.bedtime_end,
            web_filter_enabled=excluded.web_filter_enabled,
            app_blocking_enabled=excluded.app_blocking_enabled,
            location_tracking_enabled=excluded.location_tracking_enabled,
            telegram_monitoring_enabled=excluded.telegram_monitoring_enabled,
            sleep_time_enabled=excluded.sleep_time_enabled,
            updated_at=CURRENT_TIMESTAMP
        """,
        (
            child_device_id,
            payload.get("age_profile", "teenager"),
            payload.get("daily_time_limit", 300),
            bedtime_start or "21:00",
            bedtime_end or "07:00",
            int(payload.get("web_filter_enabled", False)),
            int(payload.get("app_blocking_enabled", False)),
            int(payload.get("location_tracking_enabled", True)),
            int(payload.get("telegram_monitoring_enabled", True)),
            int(payload.get("sleep_time_enabled", True)),
        )
    )
    conn.commit()
    
    # Обновляем заблокированные приложения
    if "blocked_apps" in payload:
        cur.execute("DELETE FROM blocked_apps WHERE child_device_id = ?", (child_device_id,))
        for package_name in payload["blocked_apps"]:
            cur.execute(
                "INSERT OR IGNORE INTO blocked_apps (child_device_id, package_name) VALUES (?, ?)",
                (child_device_id, package_name)
            )
        conn.commit()
    
    return {"ok": True, "message": "Настройки обновлены"}


@app.post("/api/parent-control/location")
async def send_location(
    payload: Dict,
    features: Dict = Depends(require_feature("location_tracking"))
):
    """Отправить текущее местоположение"""
    cur = conn.cursor()
    
    cur.execute(
        """
        INSERT INTO location_history 
        (child_device_id, latitude, longitude, accuracy, timestamp, address)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            payload.get("child_device_id"),
            payload.get("latitude"),
            payload.get("longitude"),
            payload.get("accuracy"),
            payload.get("timestamp"),
            payload.get("address")
        )
    )
    conn.commit()
    
    return {"ok": True}


@app.get("/api/parent-control/location/history")
async def get_location_history(
    child_device_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """Получить историю местоположений"""
    cur = conn.cursor()
    
    if start_date and end_date:
        cur.execute(
            """
            SELECT latitude, longitude, accuracy, timestamp, address
            FROM location_history
            WHERE child_device_id = ? AND date(timestamp) BETWEEN ? AND ?
            ORDER BY timestamp DESC
            """,
            (child_device_id, start_date, end_date)
        )
    else:
        cur.execute(
            """
            SELECT latitude, longitude, accuracy, timestamp, address
            FROM location_history
            WHERE child_device_id = ?
            ORDER BY timestamp DESC
            LIMIT 100
            """,
            (child_device_id,)
        )
    
    locations = [dict_from_row(row) for row in cur.fetchall()]
    return {"ok": True, "locations": locations}


@app.post("/api/parent-control/app-usage")
async def send_app_usage(payload: Dict):
    """Отправить отчет об использовании приложений"""
    cur = conn.cursor()
    
    child_device_id = payload.get("child_device_id")
    date = payload.get("date")
    usage = payload.get("usage", [])
    
    for item in usage:
        cur.execute(
            """
            INSERT INTO app_usage_reports 
            (child_device_id, package_name, app_name, usage_time, date)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(child_device_id, package_name, date) DO UPDATE SET
                usage_time=excluded.usage_time,
                app_name=excluded.app_name
            """,
            (
                child_device_id,
                item.get("package_name"),
                item.get("app_name"),
                item.get("usage_time"),
                date
            )
        )
    conn.commit()
    
    return {"ok": True}


@app.get("/api/parent-control/app-usage/report")
async def get_app_usage_report(
    child_device_id: str,
    start_date: str,
    end_date: str
):
    """Получить отчет об использовании приложений"""
    cur = conn.cursor()
    
    cur.execute(
        """
        SELECT package_name, app_name, SUM(usage_time) as total_time
        FROM app_usage_reports
        WHERE child_device_id = ? AND date BETWEEN ? AND ?
        GROUP BY package_name, app_name
        ORDER BY total_time DESC
        """,
        (child_device_id, start_date, end_date)
    )
    
    usage = [dict_from_row(row) for row in cur.fetchall()]
    total_time = sum(item.get("total_time", 0) for item in usage)
    
    return {
        "ok": True,
        "report": {
            "child_device_id": child_device_id,
            "start_date": start_date,
            "end_date": end_date,
            "usage": usage,
            "total_time": total_time
        }
    }


@app.post("/api/parent-control/alerts")
async def create_alert(payload: Dict):
    """Создать уведомление"""
    cur = conn.cursor()
    
    cur.execute(
        """
        INSERT INTO alerts 
        (child_device_id, alert_type, message, severity, timestamp, metadata)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
        """,
        (
            payload.get("child_device_id"),
            payload.get("alert_type"),
            payload.get("message"),
            payload.get("severity", "medium"),
            json.dumps(payload.get("metadata", {}))
        )
    )
    conn.commit()
    
    alert_id = cur.lastrowid
    return {"ok": True, "alert_id": alert_id}


@app.get("/api/parent-control/alerts")
async def get_alerts(
    child_device_id: str,
    unread_only: bool = False
):
    """Получить список уведомлений"""
    cur = conn.cursor()
    
    if unread_only:
        cur.execute(
            """
            SELECT * FROM alerts
            WHERE child_device_id = ? AND read = 0
            ORDER BY timestamp DESC
            LIMIT 50
            """,
            (child_device_id,)
        )
    else:
        cur.execute(
            """
            SELECT * FROM alerts
            WHERE child_device_id = ?
            ORDER BY timestamp DESC
            LIMIT 50
            """,
            (child_device_id,)
        )
    
    alerts = []
    for row in cur.fetchall():
        alert = dict_from_row(row)
        # Парсим metadata
        if alert.get("metadata"):
            try:
                alert["metadata"] = json.loads(alert["metadata"])
            except:
                alert["metadata"] = {}
        alerts.append(alert)
    
    return {"ok": True, "alerts": alerts}


@app.put("/api/parent-control/alerts/{alert_id}/read")
async def mark_alert_as_read(alert_id: int):
    """Отметить уведомление как прочитанное"""
    cur = conn.cursor()
    cur.execute(
        "UPDATE alerts SET read = 1 WHERE id = ?",
        (alert_id,)
    )
    conn.commit()
    return {"ok": True}


@app.post("/api/parent-control/time-request")
async def request_time(payload: Dict):
    """Обработать запрос ребенка на дополнительное время"""
    cur = conn.cursor()
    
    child_device_id = payload.get("child_device_id")
    requested_minutes = payload.get("requested_minutes", 15)
    reason = payload.get("reason")
    
    # Сохраняем запрос
    cur.execute(
        """
        INSERT INTO time_requests 
        (child_device_id, requested_minutes, reason, status)
        VALUES (?, ?, ?, 'pending')
        """,
        (child_device_id, requested_minutes, reason)
    )
    conn.commit()
    
    # TODO: Отправить уведомление родителю
    # Пока автоматически одобряем (в реальности нужно подтверждение родителя)
    request_id = cur.lastrowid
    
    # Автоматическое одобрение (для теста)
    cur.execute(
        """
        UPDATE time_requests 
        SET status = 'approved', 
            granted_minutes = ?,
            responded_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (requested_minutes, request_id)
    )
    conn.commit()
    
    return {
        "ok": True,
        "approved": True,
        "granted_minutes": requested_minutes,
        "message": "Запрос одобрен"
    }


# ========== Дополнительные endpoints для полной функциональности ==========

@app.get("/api/parent-control/blocked-apps")
async def get_blocked_apps(child_device_id: str):
    """Получить список заблокированных приложений"""
    cur = conn.cursor()
    cur.execute(
        "SELECT package_name FROM blocked_apps WHERE child_device_id = ?",
        (child_device_id,)
    )
    blocked_apps = [row[0] for row in cur.fetchall()]
    return {"ok": True, "blocked_apps": blocked_apps}


@app.post("/api/parent-control/blocked-apps")
async def add_blocked_app(
    payload: Dict,
    features: Dict = Depends(require_feature("app_blocking"))
):
    """Добавить приложение в список заблокированных"""
    cur = conn.cursor()
    child_device_id = payload.get("child_device_id")
    package_name = payload.get("package_name")
    
    if not child_device_id or not package_name:
        return {"ok": False, "error": "child_device_id и package_name обязательны"}
    
    cur.execute(
        "INSERT OR IGNORE INTO blocked_apps (child_device_id, package_name) VALUES (?, ?)",
        (child_device_id, package_name)
    )
    conn.commit()
    return {"ok": True, "message": "Приложение заблокировано"}


@app.delete("/api/parent-control/blocked-apps")
async def remove_blocked_app(payload: Dict):
    """Удалить приложение из списка заблокированных"""
    cur = conn.cursor()
    child_device_id = payload.get("child_device_id")
    package_name = payload.get("package_name")
    
    if not child_device_id or not package_name:
        return {"ok": False, "error": "child_device_id и package_name обязательны"}
    
    cur.execute(
        "DELETE FROM blocked_apps WHERE child_device_id = ? AND package_name = ?",
        (child_device_id, package_name)
    )
    conn.commit()
    return {"ok": True, "message": "Приложение разблокировано"}


@app.post("/api/parent-control/add-time")
async def add_time_to_child(payload: Dict):
    """Добавить время ребенку (родитель добавляет время вручную)"""
    cur = conn.cursor()
    child_device_id = payload.get("child_device_id")
    additional_minutes = payload.get("additional_minutes", 0)
    reason = payload.get("reason", "Родитель добавил время")
    
    if not child_device_id or additional_minutes <= 0:
        return {"ok": False, "error": "child_device_id и additional_minutes обязательны"}
    
    # Создаем запись о добавлении времени
    cur.execute(
        """
        INSERT INTO time_requests 
        (child_device_id, requested_minutes, reason, status, granted_minutes, responded_at)
        VALUES (?, ?, ?, 'approved', ?, CURRENT_TIMESTAMP)
        """,
        (child_device_id, additional_minutes, reason, additional_minutes)
    )
    conn.commit()
    
    # Создаем уведомление для ребенка
    cur.execute(
        """
        INSERT INTO alerts 
        (child_device_id, alert_type, message, severity, timestamp)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """,
        (
            child_device_id,
            "time_added",
            f"Родитель добавил {additional_minutes} минут. Причина: {reason}",
            "info"
        )
    )
    conn.commit()
    
    return {
        "ok": True,
        "granted_minutes": additional_minutes,
        "message": f"Добавлено {additional_minutes} минут"
    }


@app.post("/api/parent-control/device-lock")
async def lock_device(payload: Dict):
    """Заблокировать устройство ребенка"""
    cur = conn.cursor()
    child_device_id = payload.get("child_device_id")
    lock_duration_minutes = payload.get("lock_duration_minutes", 0)  # 0 = до разблокировки родителем
    
    if not child_device_id:
        return {"ok": False, "error": "child_device_id обязателен"}
    
    # Сохраняем команду блокировки
    cur.execute(
        """
        INSERT OR REPLACE INTO device_commands 
        (child_device_id, command_type, command_data, created_at)
        VALUES (?, 'lock', ?, CURRENT_TIMESTAMP)
        """,
        (child_device_id, json.dumps({"duration_minutes": lock_duration_minutes}))
    )
    conn.commit()
    
    # Создаем уведомление
    cur.execute(
        """
        INSERT INTO alerts 
        (child_device_id, alert_type, message, severity, timestamp)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """,
        (
            child_device_id,
            "device_locked",
            f"Устройство заблокировано родителем" + (f" на {lock_duration_minutes} минут" if lock_duration_minutes > 0 else ""),
            "high"
        )
    )
    conn.commit()
    
    return {"ok": True, "message": "Команда блокировки отправлена"}


@app.post("/api/parent-control/device-unlock")
async def unlock_device(payload: Dict):
    """Разблокировать устройство ребенка"""
    cur = conn.cursor()
    child_device_id = payload.get("child_device_id")
    
    if not child_device_id:
        return {"ok": False, "error": "child_device_id обязателен"}
    
    # Сохраняем команду разблокировки
    cur.execute(
        """
        INSERT OR REPLACE INTO device_commands 
        (child_device_id, command_type, command_data, created_at)
        VALUES (?, 'unlock', '{}', CURRENT_TIMESTAMP)
        """,
        (child_device_id,)
    )
    conn.commit()
    
    return {"ok": True, "message": "Команда разблокировки отправлена"}


@app.get("/api/parent-control/statistics")
async def get_statistics(child_device_id: str, date: Optional[str] = None):
    """Получить статистику для родителя"""
    cur = conn.cursor()
    
    if not date:
        from datetime import datetime
        date = datetime.now().strftime("%Y-%m-%d")
    
    # Статистика использования приложений за день
    cur.execute(
        """
        SELECT SUM(usage_time) as total_time
        FROM app_usage_reports
        WHERE child_device_id = ? AND date = ?
        """,
        (child_device_id, date)
    )
    total_usage = cur.fetchone()[0] or 0
    total_usage_hours = total_usage // 3600
    total_usage_minutes = (total_usage % 3600) // 60
    
    # Количество угроз из Telegram (из таблицы threats)
    cur.execute(
        """
        SELECT COUNT(*) 
        FROM threats t
        JOIN contacts c ON t.contact_id = c.id
        WHERE c.tg_id IN (
            SELECT DISTINCT tg_id FROM contacts WHERE last_message_time >= datetime('now', '-24 hours')
        )
        """,
    )
    threats_count = cur.fetchone()[0] or 0
    
    # Последнее местоположение
    cur.execute(
        """
        SELECT latitude, longitude, timestamp, address
        FROM location_history
        WHERE child_device_id = ?
        ORDER BY timestamp DESC
        LIMIT 1
        """,
        (child_device_id,)
    )
    last_location_row = cur.fetchone()
    last_location = None
    if last_location_row:
        last_location = {
            "latitude": last_location_row[0],
            "longitude": last_location_row[1],
            "timestamp": last_location_row[2],
            "address": last_location_row[3]
        }
    
    # Батарея (из последнего уведомления или заглушка)
    battery_level = None
    cur.execute(
        """
        SELECT message, timestamp
        FROM alerts
        WHERE child_device_id = ? AND alert_type = 'low_battery'
        ORDER BY timestamp DESC
        LIMIT 1
        """,
        (child_device_id,)
    )
    battery_alert = cur.fetchone()
    if battery_alert:
        # Парсим уровень батареи из сообщения
        import re
        match = re.search(r'(\d+)%', battery_alert[0])
        if match:
            battery_level = int(match.group(1))
    
    return {
        "ok": True,
        "statistics": {
            "date": date,
            "online_time": {
                "hours": total_usage_hours,
                "minutes": total_usage_minutes,
                "total_seconds": total_usage
            },
            "threats_count": threats_count,
            "battery_level": battery_level,
            "last_location": last_location
        }
    }


@app.put("/api/parent-control/time-request/{request_id}/approve")
async def approve_time_request(request_id: int, payload: Dict):
    """Одобрить запрос ребенка на дополнительное время"""
    cur = conn.cursor()
    granted_minutes = payload.get("granted_minutes")
    parent_response = payload.get("parent_response", "Одобрено")
    
    cur.execute(
        """
        UPDATE time_requests 
        SET status = 'approved', 
            granted_minutes = ?,
            parent_response = ?,
            responded_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (granted_minutes, parent_response, request_id)
    )
    
    if cur.rowcount == 0:
        return {"ok": False, "error": "Запрос не найден"}
    
    # Получаем информацию о запросе
    cur.execute("SELECT child_device_id, requested_minutes FROM time_requests WHERE id = ?", (request_id,))
    request_row = cur.fetchone()
    if request_row:
        child_device_id = request_row[0]
        requested_minutes = request_row[1]
        
        # Создаем уведомление для ребенка
        cur.execute(
            """
            INSERT INTO alerts 
            (child_device_id, alert_type, message, severity, timestamp)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                child_device_id,
                "time_request_approved",
                f"Ваш запрос на {requested_minutes} минут одобрен! Добавлено {granted_minutes} минут.",
                "success"
            )
        )
    
    conn.commit()
    return {"ok": True, "message": "Запрос одобрен"}


@app.put("/api/parent-control/time-request/{request_id}/reject")
async def reject_time_request(request_id: int, payload: Dict):
    """Отклонить запрос ребенка на дополнительное время"""
    cur = conn.cursor()
    parent_response = payload.get("parent_response", "Отклонено")
    
    cur.execute(
        """
        UPDATE time_requests 
        SET status = 'rejected', 
            parent_response = ?,
            responded_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (parent_response, request_id)
    )
    
    if cur.rowcount == 0:
        return {"ok": False, "error": "Запрос не найден"}
    
    # Получаем информацию о запросе
    cur.execute("SELECT child_device_id, requested_minutes FROM time_requests WHERE id = ?", (request_id,))
    request_row = cur.fetchone()
    if request_row:
        child_device_id = request_row[0]
        requested_minutes = request_row[1]
        
        # Создаем уведомление для ребенка
        cur.execute(
            """
            INSERT INTO alerts 
            (child_device_id, alert_type, message, severity, timestamp)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                child_device_id,
                "time_request_rejected",
                f"Ваш запрос на {requested_minutes} минут отклонен. {parent_response}",
                "medium"
            )
        )
    
    conn.commit()
    return {"ok": True, "message": "Запрос отклонен"}


@app.get("/api/parent-control/time-requests")
async def get_time_requests(child_device_id: str, status: Optional[str] = None):
    """Получить список запросов на время"""
    cur = conn.cursor()
    
    if status:
        cur.execute(
            """
            SELECT * FROM time_requests
            WHERE child_device_id = ? AND status = ?
            ORDER BY created_at DESC
            LIMIT 50
            """,
            (child_device_id, status)
        )
    else:
        cur.execute(
            """
            SELECT * FROM time_requests
            WHERE child_device_id = ?
            ORDER BY created_at DESC
            LIMIT 50
            """,
            (child_device_id,)
        )
    
    requests = [dict_from_row(row) for row in cur.fetchall()]
    return {"ok": True, "requests": requests}


@app.get("/api/parent-control/device-commands")
async def get_device_commands(child_device_id: str):
    """Получить последние команды для устройства (блокировка/разблокировка)"""
    cur = conn.cursor()
    
    cur.execute(
        """
        SELECT * FROM device_commands
        WHERE child_device_id = ?
        ORDER BY created_at DESC
        LIMIT 10
        """,
        (child_device_id,)
    )
    
    commands = []
    for row in cur.fetchall():
        cmd = dict_from_row(row)
        if cmd.get("command_data"):
            try:
                cmd["command_data"] = json.loads(cmd["command_data"])
            except:
                cmd["command_data"] = {}
        commands.append(cmd)
    
    return {"ok": True, "commands": commands}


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




@app.post("/api/ingest")
async def ingest_message(
    payload: IngestMessage,
    features: Dict = Depends(require_feature("ai_analysis"))
):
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
        
        # Создаем уведомление для родителя через систему alerts
        # Получаем child_device_id из настроек (предполагаем что есть связь)
        cur.execute("SELECT child_device_id FROM parent_control_settings LIMIT 1")
        child_row = cur.fetchone()
        if child_row:
            child_device_id = child_row[0]
            
            # Формируем сообщение об угрозе
            threat_reason = contact.get("reason", "Обнаружена угроза")
            threat_type = "suspicious_telegram"
            severity = "high"
            
            # Определяем тип угрозы из AI анализа
            if threat.get("ai_analysis"):
                ai_threat_type = threat["ai_analysis"].get("threat_type", "unknown")
                if ai_threat_type == "fraud":
                    threat_type = "telegram_fraud"
                    severity = "critical"
                elif ai_threat_type in ["bullying", "aggression"]:
                    threat_type = "telegram_bullying"
                    severity = "high"
                elif ai_threat_type == "grooming":
                    threat_type = "telegram_grooming"
                    severity = "critical"
            
            # Проверяем файл
            if threat.get("file_analysis"):
                file_threat = threat["file_analysis"]
                if file_threat.get("score", 0) >= 70:
                    threat_type = "dangerous_file"
                    severity = "critical"
                    threat_reason = f"Опасный файл: {file_threat.get('explanation', '')}"
            
            message = f"⚠️ Угроза от {contact.get('name', 'Неизвестный')}: {threat_reason}"
            if payload.text:
                message += f"\nСообщение: {payload.text[:100]}"
            if payload.file_name:
                message += f"\nФайл: {payload.file_name}"
            
            cur.execute(
                """
                INSERT INTO alerts 
                (child_device_id, alert_type, message, severity, timestamp, metadata)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
                """,
                (
                    child_device_id,
                    threat_type,
                    message,
                    severity,
                    json.dumps({
                        "contact_id": contact_id,
                        "contact_name": contact.get("name"),
                        "tg_id": contact.get("tg_id"),
                        "threat_score": contact["threat_score"],
                        "ai_analysis": threat.get("ai_analysis"),
                        "file_analysis": threat.get("file_analysis")
                    })
                )
            )
            conn.commit()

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



if __name__ == "__main__":
    import uvicorn
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    logger.info("🚀 Запуск Telegram Sentinel API сервера...")
    logger.info("🌐 API: http://localhost:8020")
    uvicorn.run(app, host="0.0.0.0", port=8020, log_level="info")
