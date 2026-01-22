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

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import hmac
import hashlib
import urllib.parse
import time
import jwt

try:
    # Используем локальный backend.ai_analyzer (а не корневой)
    from .ai_analyzer import get_analyzer, analyze_screen_text
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    get_analyzer = None
    analyze_screen_text = None
DB_PATH = "database.db"
SUSPICIOUS_WORDS = ["crypto", "bitcoin", "scheme", "free", "airdrop", "1xbet", "btc", "usdt", "бесплатно"]
DANGEROUS_EXTS = [".apk", ".exe", ".bat"]
HIGH_RISK_COUNTRIES = {"Казахстан", "Беларусь", "Кыргызстан"}
SUSPICIOUS_GROUPS = {"Быстрые деньги", "Криптоинвестиции", "Знакомства 18+"}
ROOT = Path(__file__).resolve().parent.parent
FORWARDER_PATH = ROOT / "forwarder" / "forwarder.py"

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
if not BOT_TOKEN:
    try:
        bot_cfg_path = (Path(__file__).resolve().parent.parent / "telegram-bot" / "config.py")
        cfg_text = bot_cfg_path.read_text(encoding="utf-8", errors="ignore")
        import re
        m = re.search(r'^\s*BOT_TOKEN\s*=\s*"(.*?)"\s*$', cfg_text, flags=re.MULTILINE)
        if m:
            BOT_TOKEN = m.group(1)
    except Exception:
        pass
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-key-in-production")
OFFICIAL_KEYS = {
    'android': {
        'api_id': 4,
        'api_hash': '014b35b6184100b085b0d0572f9b5103'
    },
    'ios': {
        'api_id': 1,
        'api_hash': 'b6f154c470c6e7c6d2c7c5b9c7e7c9b5'
    },
    'desktop': {
        'api_id': 2040,
        'api_hash': 'b18441a1ff607e10a989891a5462e627'
    },
    'web': {
        'api_id': 2040,
        'api_hash': 'b18441a1ff607e10a989891a5462e627'
    }
}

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

# --- very simple in-memory rate limit for /analyze_text (MVP) ---
_RL_BUCKET: Dict[str, List[float]] = {}  # key -> timestamps
_RL_WINDOW_SEC = int(os.getenv("ANALYZE_RL_WINDOW_SEC", "30"))
_RL_MAX_REQ = int(os.getenv("ANALYZE_RL_MAX_REQ", "60"))


class Settings(BaseModel):
    monitoring_enabled: bool = True
    sensitivity: int = 60
    whitelist: List[str] = []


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


class AnalyzeTextRequest(BaseModel):
    text: str
    package_name: str | None = None


class AnalyzeTextResponse(BaseModel):
    risk_score: float
    category: str
    reason: str
    raw: Dict | None = None


active_websockets: Set[WebSocket] = set()
forwarder_proc: Optional[subprocess.Popen] = None


def ensure_column(table: str, column: str, ddl: str) -> None:
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table})")
    cols = {r["name"] for r in cur.fetchall()}
    if column not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
        conn.commit()


def dict_from_row(row: sqlite3.Row) -> Dict:
    return {k: row[k] for k in row.keys()}


def detect_platform_from_request(request: Request) -> str:
    """
    Автоматическое определение платформы из User-Agent или заголовков
    """
    user_agent = request.headers.get("user-agent", "").lower()
    
    # Проверяем Telegram WebApp platform (если доступен)
    platform_header = request.headers.get("x-platform", "").lower()
    if platform_header in OFFICIAL_KEYS:
        return platform_header
    
    # Определяем по User-Agent
    if "android" in user_agent:
        return "android"
    elif "iphone" in user_agent or "ipad" in user_agent or "ios" in user_agent:
        return "ios"
    elif "windows" in user_agent or "mac" in user_agent or "linux" in user_agent:
        return "desktop"
    elif "web" in user_agent or "chrome" in user_agent or "firefox" in user_agent or "safari" in user_agent:
        return "web"
    else:
        # По умолчанию Android (самый распространенный)
        return "android"


def get_keys_for_platform(platform: str) -> Dict:
    return OFFICIAL_KEYS.get(platform, OFFICIAL_KEYS['android'])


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
    if contact.get("status") == "blocked":
        return {"threat_score": int(contact.get("threat_score") or 0), "status": "blocked", "signals": ["контакт заблокирован"]}

    if not AI_AVAILABLE or not get_analyzer:
        return {
            "threat_score": 0,
            "status": "unknown",
            "signals": ["AI анализатор недоступен (установите зависимость openai и задайте OPENAI_API_KEY)"],
        }

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {"threat_score": 0, "status": "unknown", "signals": ["OPENAI_API_KEY не настроен"]}

    analyzer = get_analyzer(api_key=api_key)
    ai_result = analyzer.analyze_interaction(contact)
    if not ai_result:
        return {"threat_score": 0, "status": "unknown", "signals": ["ошибка AI анализа (нет результата)"]}

    final_score = min(100, max(0, int(ai_result.get("score", 0))))

    danger_threshold = max(30, min(100, sensitivity))
    warning_threshold = max(10, danger_threshold - 25)
    if final_score >= danger_threshold:
        status = "danger"
    elif final_score >= warning_threshold:
        status = "warning"
    else:
        status = "safe"

    signals: List[str] = []
    explanation = (ai_result.get("explanation") or "").strip()
    if explanation:
        signals.append(explanation)
    risk_factors = ai_result.get("risk_factors") or []
    if isinstance(risk_factors, list):
        for rf in risk_factors:
            if rf and isinstance(rf, str):
                signals.append(rf.strip())

    result = {"threat_score": final_score, "status": status, "signals": signals}
    result["ai_analysis"] = ai_result
    return result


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
            "INSERT INTO child_config (id, api_id, api_hash, phone, history_limit, session_string) VALUES (1, NULL, NULL, NULL, 0, NULL)"
        )
        conn.commit()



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

    if threats_today >= 5 or threats_last_hour >= 2:
        risk_level = "high"
    elif threats_today >= 2:
        risk_level = "medium"
    else:
        risk_level = "low"
    hourly_activity = [0] * 24
    cur.execute(
        "SELECT strftime('%H', sent_at) AS hh, COUNT(*) AS cnt FROM messages WHERE sent_at >= ? GROUP BY hh",
        (today_start,),
    )
    for row in cur.fetchall():
        try:
            hourly_activity[int(row["hh"])] = row["cnt"]
        except Exception:
            continue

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
        "hourly_activity": hourly_activity,
        "top_contacts": top_contacts,
    }


@app.get("/api/contacts")
async def get_contacts():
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
        base["signals"] = [base["reason"]] if base.get("reason") else []
        contacts.append(base)
    return contacts


@app.get("/api/activity")
async def get_activity():
    cur = conn.cursor()
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    counts = [0] * 24
    cur.execute(
        "SELECT strftime('%H', sent_at) AS hh, COUNT(*) AS cnt FROM messages WHERE sent_at >= ? GROUP BY hh",
        (today_start,),
    )
    for row in cur.fetchall():
        try:
            counts[int(row["hh"])] = row["cnt"]
        except Exception:
            continue
    return {"hours": list(range(24)), "counts": counts}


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
    
    # Для request_code и code ждем завершения и перехватываем вывод
    if mode in ["request_code", "code"]:
        try:
            result = subprocess.run(
                cmd,
                cwd=str(FORWARDER_PATH.parent),
                capture_output=True,
                text=True,
                timeout=60,
                encoding="utf-8",
                errors="replace"
            )
            # Собираем все сообщения об ошибках
            all_output = (result.stdout or "") + (result.stderr or "")
            
            if result.returncode != 0:
                error_lines = [line for line in all_output.split('\n') if 'error' in line.lower() or 'exception' in line.lower() or 'failed' in line.lower()]
                if error_lines:
                    error_msg = '\n'.join(error_lines[:3])  # Первые 3 строки с ошибками
                else:
                    error_msg = all_output.strip() or f"Неизвестная ошибка (код {result.returncode})"
                raise RuntimeError(error_msg)
            
            # Проверяем успешный вывод
            output = all_output.strip()
            if "[forwarder] Код отправлен" in output or "Авторизация" in output:
                return output
            return output or f"started mode={mode}"
        except subprocess.TimeoutExpired:
            raise RuntimeError("Запрос кода превысил время ожидания (60 сек). Проверьте интернет соединение и номер телефона.")
        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"Ошибка запуска forwarder: {str(e)}")
    else:
        # Для режима run запускаем в фоне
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
    if not AI_AVAILABLE:
        status["message"] = "Библиотека openai не установлена. Установите: pip install openai python-dotenv"
        return status
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "sk-your-key-here":
        status["message"] = "OPENAI_API_KEY не настроен. Создайте файл backend/.env с ключом"
        return status
    status["key_configured"] = True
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


@app.get("/health")
async def health():
    return {"ok": True, "service": "telesafe-backend", "time": datetime.now().isoformat()}


def _client_key_from_request(request: Request) -> str:
    # best-effort: если стоит reverse proxy, возьми первый IP из X-Forwarded-For
    xff = request.headers.get("x-forwarded-for", "").strip()
    if xff:
        return xff.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "anon"


@app.post("/analyze_text", response_model=AnalyzeTextResponse)
async def analyze_text(req: AnalyzeTextRequest, request: Request):
    """
    MVP endpoint для Android AccessibilityService:
    принимает текст "с экрана" и возвращает risk_score (0..1) + category + reason.
    """
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text is required")

    # rate limit по IP (best-effort)
    client_key = _client_key_from_request(request)

    now = time.time()
    bucket = _RL_BUCKET.get(client_key, [])
    bucket = [ts for ts in bucket if now - ts <= _RL_WINDOW_SEC]
    if len(bucket) >= _RL_MAX_REQ:
        raise HTTPException(status_code=429, detail="rate limit exceeded")
    bucket.append(now)
    _RL_BUCKET[client_key] = bucket

    if not analyze_screen_text:
        raise HTTPException(status_code=500, detail="analyzer not available (missing analyze_screen_text)")

    result = analyze_screen_text(text)

    # В проде лучше не отдавать raw; оставим только при ANALYZE_DEBUG=1
    debug_enabled = os.getenv("ANALYZE_DEBUG", "0") == "1"
    return AnalyzeTextResponse(
        risk_score=float(result.get("risk_score", 0.0)),
        category=str(result.get("category", "unknown")),
        reason=str(result.get("reason", "")),
        raw=(result.get("raw") if debug_enabled else None),
    )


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
    cfg = current_child_config()
    # Определяем платформу по текущим ключам (если есть)
    platform = None
    if cfg.get("api_id") and cfg.get("api_hash"):
        for plat, keys in OFFICIAL_KEYS.items():
            if keys['api_id'] == cfg.get("api_id") and keys['api_hash'] == cfg.get("api_hash"):
                platform = plat
                break
    cfg["platform"] = platform
    cfg["available_platforms"] = list(OFFICIAL_KEYS.keys())
    return cfg


@app.post("/api/child/config")
async def set_child_config(payload: Dict):
    cur = conn.cursor()
    
    # Если указана платформа, используем ее ключи
    platform = payload.get("platform")
    api_id = payload.get("api_id")
    api_hash = payload.get("api_hash")
    
    if platform and platform in OFFICIAL_KEYS:
        keys = get_keys_for_platform(platform)
        api_id = keys['api_id']
        api_hash = keys['api_hash']
    elif api_id and api_hash:
        # Используем переданные вручную ключи
        pass
    else:
        # Если ничего не указано, но есть сохраненные ключи - оставляем их
        cfg = current_child_config()
        if cfg.get("api_id") and cfg.get("api_hash"):
            api_id = cfg["api_id"]
            api_hash = cfg["api_hash"]
        else:
            # По умолчанию Android
            keys = get_keys_for_platform("android")
            api_id = keys['api_id']
            api_hash = keys['api_hash']
    
    cur.execute(
        """
        INSERT INTO child_config (id, api_id, api_hash, phone, history_limit, session_string)
        VALUES (1, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            api_id=excluded.api_id,
            api_hash=excluded.api_hash,
            phone=excluded.phone,
            history_limit=excluded.history_limit,
            session_string=COALESCE(excluded.session_string, child_config.session_string)
        """,
        (
            api_id,
            api_hash,
            payload.get("phone"),
            payload.get("history_limit", 0),
            payload.get("session_string"),
        ),
    )
    conn.commit()
    return {"ok": True}


@app.post("/api/child/request_code")
async def child_request_code(request: Request):
    try:
        cfg = current_child_config()
        
        # Используем платформу из конфигурации, если есть, иначе определяем автоматически
        platform = cfg.get("platform") or detect_platform_from_request(request)
        if not cfg.get("api_id") or not cfg.get("api_hash"):
            # Если ключей нет, берем из платформы
            keys = get_keys_for_platform(platform)
            cur = conn.cursor()
            cur.execute(
                "UPDATE child_config SET api_id = ?, api_hash = ? WHERE id = 1",
                (keys['api_id'], keys['api_hash'])
            )
            conn.commit()
            cfg = current_child_config()
        
        # Проверяем наличие номера телефона
        if not cfg.get("phone"):
            raise HTTPException(status_code=400, detail="Номер телефона не указан. Сначала сохраните настройки.")
        
        # Проверяем наличие ключей
        if not cfg.get("api_id") or not cfg.get("api_hash"):
            raise HTTPException(status_code=400, detail="API ключи не настроены. Сохраните конфигурацию с платформой.")
        
        msg = start_forwarder("request_code")
        return {"ok": True, "message": msg, "platform": platform}
    except HTTPException:
        raise
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка запроса кода: {str(e)}")


@app.post("/api/child/confirm_code")
async def child_confirm_code(body: Dict, request: Request):
    code = body.get("code")
    if not code:
        return {"ok": False, "error": "code required"}
    cfg = current_child_config()
    if not cfg.get("api_id") or not cfg.get("api_hash"):
        platform = detect_platform_from_request(request)
        keys = get_keys_for_platform(platform)
        cur = conn.cursor()
        cur.execute(
            "UPDATE child_config SET api_id = ?, api_hash = ? WHERE id = 1",
            (keys['api_id'], keys['api_hash'])
        )
        conn.commit()
    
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
    cur = conn.cursor()
    ts = payload.timestamp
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
    settings = current_settings()
    threat = calculate_threat(contact, sensitivity=settings.sensitivity)
    contact["threat_score"] = threat["threat_score"]
    contact["status"] = threat["status"]
    contact["reason"] = "; ".join(threat["signals"]) or contact.get("reason")


    cur.execute(
        """
        UPDATE contacts SET threat_score = ?, status = ?, reason = ?, messages_today = messages_today + 1
        WHERE id = ?
        """,
        (contact["threat_score"], contact["status"], contact["reason"], contact_id),
    )
    conn.commit()
    cur.execute("INSERT INTO messages (contact_id, sent_at) VALUES (?, ?)", (contact_id, ts))
    conn.commit()

    if contact["status"] == "danger":
        await add_threat(contact_id, contact["name"], contact.get("reason") or "Высокий риск")

    return {"ok": True, "contact_id": contact_id, "status": contact["status"], "score": contact["threat_score"]}


@app.websocket("/ws/alerts")
async def websocket_alerts(ws: WebSocket):
    await ws.accept()
    active_websockets.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        active_websockets.discard(ws)


def verify_telegram_init_data(init_data: str) -> Optional[Dict]:
    if not BOT_TOKEN:
        return {"id": 1, "first_name": "Test User"}
    try:
        parsed = urllib.parse.parse_qs(init_data)
        if 'hash' not in parsed:
            return None
        received_hash = parsed['hash'][0]
        data_check = {k: v[0] if isinstance(v, list) else v 
                     for k, v in parsed.items() if k != 'hash'}
        
        data_check_string = '\n'.join(f"{k}={v}" for k, v in sorted(data_check.items()))
        secret_key = hmac.new(
            "WebAppData".encode(),
            BOT_TOKEN.encode(),
            hashlib.sha256
        ).digest()
        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()
        if calculated_hash != received_hash:
            return None
        if 'auth_date' in data_check:
            auth_date = int(data_check['auth_date'])
            if time.time() - auth_date > 86400:
                return None
        user_data = {}
        if 'user' in data_check:
            user_data = json.loads(data_check['user'])
        return user_data
        
    except Exception as e:
        print(f"Ошибка проверки initData: {e}")
        return None


@app.post("/api/auth/telegram")
async def auth_telegram(payload: Dict):
    init_data = payload.get("init_data", "")
    if not init_data:
        raise HTTPException(status_code=400, detail="init_data required")
    
    user_data = verify_telegram_init_data(init_data)
    if not user_data:
        raise HTTPException(status_code=401, detail="Invalid init_data")
    cur = conn.cursor()
    user_id = user_data.get("id")
    first_name = user_data.get("first_name", "")
    last_name = user_data.get("last_name", "")
    username = user_data.get("username", "")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            tg_id INTEGER UNIQUE,
            first_name TEXT,
            last_name TEXT,
            username TEXT,
            created_at DATETIME,
            updated_at DATETIME
        )
    """)
    cur.execute("SELECT id FROM users WHERE tg_id = ?", (user_id,))
    row = cur.fetchone()
    
    if row:
        user_db_id = row["id"]
        cur.execute(
            "UPDATE users SET first_name = ?, last_name = ?, username = ?, updated_at = ? WHERE id = ?",
            (first_name, last_name, username, datetime.now(), user_db_id)
        )
    else:
        cur.execute(
            "INSERT INTO users (tg_id, first_name, last_name, username, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, first_name, last_name, username, datetime.now(), datetime.now())
        )
        user_db_id = cur.lastrowid
    conn.commit()
    token = jwt.encode(
        {
            "user_id": user_db_id,
            "tg_id": user_id,
            "exp": int(time.time()) + 86400 * 7  # 7 дней
        },
        JWT_SECRET,
        algorithm="HS256"
    )
    
    return {
        "token": token,
        "user": {
            "id": user_db_id,
            "tg_id": user_id,
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
        }
    }


init_db()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8020,
        reload=True,
        log_level="info"
    )

