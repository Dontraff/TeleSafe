"""main.py - Объединенный сервер FastAPI со статикой и API"""
from __future__ import annotations

import asyncio
import json
import random
import signal
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import Scope, Receive, Send
import aiohttp
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler
from telegram.error import Conflict
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Отключаем логирование ошибок Conflict от telegram библиотеки
telegram_logger = logging.getLogger("telegram.ext.Updater")
telegram_logger.setLevel(logging.WARNING)  # Только WARNING и выше, игнорируем ERROR для Conflict
# --- Конфигурация ---------------------------------------------------------
DB_PATH = "database.db"
HOURLY_ACTIVITY = [0, 0, 1, 2, 0, 1, 5, 10, 15, 20, 25, 30, 25, 20, 15, 20, 25, 30, 35, 40, 35, 30, 20, 10]
SUSPICIOUS_WORDS = ["crypto", "bitcoin", "scheme", "free", "airdrop", "1xbet", "btc", "usdt", "бесплатно"]
DANGEROUS_EXTS = [".apk", ".exe", ".bat"]
HIGH_RISK_COUNTRIES = {"Казахстан", "Беларусь", "Кыргызстан"}
SUSPICIOUS_GROUPS = {"Быстрые деньги", "Криптоинвестиции", "Знакомства 18+"}
FORCE_ALERT_ON_MESSAGE = True
ROOT = Path(__file__).resolve().parent
FORWARDER_PATH = ROOT / "forwarder" / "forwarder.py"

# Telegram bot config
try:
    import sys
    sys.path.insert(0, str(ROOT / "telegram-bot"))
    from config import BOT_TOKEN, PARENT_CHAT_ID, MINI_APP_URL
except ImportError:
    BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
    PARENT_CHAT_ID = None
    MINI_APP_URL = "https://your-ngrok-url.ngrok-free.dev"

# --- Инициализация приложения ---------------------------------------------
app = FastAPI(title="Telegram Sentinel API")

# УБИРАЕМ старый CORS и добавляем новый КОМПЛЕКСНЫЙ
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Разрешаем ВСЕ источники
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD"],
    allow_headers=["*"],
    expose_headers=["*"],  # Важно для браузера
)

# Middleware для добавления CORS заголовков ко всем ответам
class CORSMiddlewareStatic(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        
        # Добавляем CORS заголовки ко всем ответам
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS, HEAD"
        response.headers["Access-Control-Allow-Headers"] = "*"
        response.headers["Access-Control-Expose-Headers"] = "*"
        
        # Добавляем заголовок для обхода ngrok warning page
        if "ngrok-skip-browser-warning" in request.headers:
            # Если клиент отправил этот заголовок, мы уже обработали запрос
            pass
        
        return response

# Добавляем middleware ПЕРЕД другими middleware
app.add_middleware(CORSMiddlewareStatic)

# Кастомный StaticFiles с CORS заголовками
class CORSStaticFiles(StaticFiles):
    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def send_wrapper(message):
            if message['type'] == 'http.response.start':
                # Добавляем CORS заголовки к статике
                headers = dict(message.get('headers', []))
                headers[b'access-control-allow-origin'] = b'*'
                headers[b'access-control-allow-methods'] = b'GET, OPTIONS, HEAD'
                headers[b'access-control-allow-headers'] = b'*'
                headers[b'access-control-expose-headers'] = b'*'
                message['headers'] = [(k, v) for k, v in headers.items()]
            await send(message)
        
        await super().__call__(scope, receive, send_wrapper)

# Статические файлы - используем backend/static или mini-app
static_dir = ROOT / "backend" / "static"
if not static_dir.exists():
    static_dir = ROOT / "mini-app"
app.mount("/static", CORSStaticFiles(directory=str(static_dir)), name="static")

# База данных
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row

# WebSocket подключения
active_websockets: Set[WebSocket] = set()

# Процесс forwarder
forwarder_proc: Optional[subprocess.Popen] = None

# Telegram бот
bot_app: Optional[Application] = None


# --- Модели ---------------------------------------------------------------
class Settings(BaseModel):
    monitoring_enabled: bool = True
    sensitivity: int = 60
    whitelist: List[str] = []


class IngestMessage(BaseModel):
    peer_id: str | None = None
    name: str | None = None
    phone: str | None = None
    username: str | None = None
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


# --- Хелперы --------------------------------------------------------------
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
        logger.warning("⚠ Нет записи в child_config с id=1")
        return {"api_id": None, "api_hash": None, "phone": None, "history_limit": 0}
    result = dict_from_row(row)
    return result


# --- Логика детекции ------------------------------------------------------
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

    score = min(100, score)
    danger_threshold = max(30, min(100, sensitivity))
    warning_threshold = max(10, danger_threshold - 25)
    if score >= danger_threshold:
        status = "danger"
    elif score >= warning_threshold:
        status = "warning"
    else:
        status = "safe"

    if contact.get("status") == "blocked":
        status = "blocked"

    return {"threat_score": score, "status": status, "signals": signals}


# --- Инициализация БД -----------------------------------------------------
def init_db() -> None:
    cur = conn.cursor()

    # Создание таблиц
    tables_sql = [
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
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS threats (
            id INTEGER PRIMARY KEY,
            contact_id INTEGER,
            contact_name TEXT,
            reason TEXT,
            created_at DATETIME
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            monitoring_enabled INTEGER,
            sensitivity INTEGER,
            whitelist TEXT
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS child_config (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            api_id INTEGER,
            api_hash TEXT,
            phone TEXT,
            history_limit INTEGER DEFAULT 0
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS children (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT,
            tg_username TEXT,
            status TEXT DEFAULT 'active',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_seen DATETIME
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY,
            contact_id INTEGER,
            sent_at DATETIME
        )
        """
    ]

    for sql in tables_sql:
        cur.execute(sql)

    conn.commit()

    # Добавление недостающих колонок
    ensure_column("contacts", "username", "TEXT")
    ensure_column("threats", "username", "TEXT")

    # Удаление демо данных для записи видео
    logger.info("Очистка демо данных...")
    cur.execute("DELETE FROM contacts WHERE name IN ('Друг', 'CryptoGuy', 'NightOwl')")
    deleted_contacts = cur.rowcount
    cur.execute("DELETE FROM threats WHERE contact_name IN ('Друг', 'CryptoGuy', 'NightOwl')")
    deleted_threats = cur.rowcount
    cur.execute("UPDATE contacts SET status = 'safe' WHERE status = 'blocked'")  # Разблокируем всех
    unblocked = cur.rowcount
    conn.commit()
    if deleted_contacts > 0 or deleted_threats > 0 or unblocked > 0:
        logger.info(f"Очистка: удалено {deleted_contacts} контактов, {deleted_threats} угроз, разблокировано {unblocked} контактов")

    # Добавление тестовых данных - ОТКЛЮЧЕНО для записи видео
    # cur.execute("SELECT COUNT(*) AS cnt FROM contacts")
    # if cur.fetchone()["cnt"] == 0:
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
        ]

        for contact in seed_contacts:
            cur.execute(
                """
                INSERT INTO contacts (name, phone, country, account_age_days, threat_score, status, reason, 
                                      last_message_time, last_file, last_message_text, messages_today,
                                      common_chats, is_mutual_contact, suspicious_groups, repeat_broadcast, 
                                      adds_without_consent, first_message_ad, leaves_after_post)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    contact["name"],
                    contact["phone"],
                    contact["country"],
                    contact["account_age_days"],
                    contact.get("threat_score", 0),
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
    # Демо данные отключены для записи видео

    # Настройки по умолчанию
    cur.execute("SELECT COUNT(*) AS cnt FROM settings")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            "INSERT INTO settings (id, monitoring_enabled, sensitivity, whitelist) VALUES (1, 1, 60, ?)",
            (json.dumps([]),),
        )

    # Конфиг child по умолчанию
    cur.execute("SELECT COUNT(*) AS cnt FROM child_config")
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            "INSERT INTO child_config (id, api_id, api_hash, phone, history_limit) VALUES (1, NULL, NULL, NULL, 0)"
        )

    # Добавляем колонки в children если таблица существует
    try:
        cur.execute("SELECT COUNT(*) FROM children")
        ensure_column("children", "status", "TEXT DEFAULT 'active'")
        ensure_column("children", "created_at", "DATETIME DEFAULT CURRENT_TIMESTAMP")
        ensure_column("children", "last_seen", "DATETIME")
    except Exception:
        pass  # Таблица еще не создана, это нормально

    conn.commit()


# --- WebSocket алерты -----------------------------------------------------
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


async def add_threat(contact_id: int, contact_name: str, reason: str, username: str | None = None) -> Dict:
    cur = conn.cursor()
    now = datetime.now()
    
    # Проверяем наличие колонки username в threats
    cur.execute("PRAGMA table_info(threats)")
    columns = [col[1] for col in cur.fetchall()]
    has_username = "username" in columns
    
    if has_username:
        cur.execute(
            "INSERT INTO threats (contact_id, contact_name, reason, username, created_at) VALUES (?, ?, ?, ?, ?)",
            (contact_id, contact_name, reason, username, now),
        )
    else:
        cur.execute(
            "INSERT INTO threats (contact_id, contact_name, reason, created_at) VALUES (?, ?, ?, ?)",
            (contact_id, contact_name, reason, now),
        )
    conn.commit()
    threat = {
        "contact_id": contact_id, 
        "contact_name": contact_name, 
        "username": username,
        "reason": reason, 
        "created_at": now.isoformat()
    }
    await broadcast_alert({"type": "threat", "data": threat})
    return threat


# --- Управление forwarder -------------------------------------------------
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

    logger.info(f"=== ПРОВЕРКА КОНФИГУРАЦИИ ДЛЯ FORWARDER ===")
    logger.info(f"Конфигурация из БД: api_id={cfg.get('api_id')}, "
                f"api_hash={'заполнен' if cfg.get('api_hash') else 'пусто'}, "
                f"phone={'заполнен' if cfg.get('phone') else 'пусто'}")

    # Проверяем что все поля заполнены (не None и не пустая строка)
    missing = []

    api_id = cfg.get("api_id")
    if not api_id or (isinstance(api_id, str) and api_id.strip() == ""):
        missing.append("API ID")
    else:
        # Преобразуем в int если строка
        try:
            api_id = int(api_id)
        except (ValueError, TypeError):
            missing.append("API ID (должно быть числом)")

    api_hash = cfg.get("api_hash")
    if not api_hash or (isinstance(api_hash, str) and api_hash.strip() == ""):
        missing.append("API Hash")

    phone = cfg.get("phone")
    if not phone or (isinstance(phone, str) and phone.strip() == ""):
        missing.append("номер телефона")

    if missing:
        logger.error(f"✗ ОШИБКА: Не заполнены обязательные поля: {missing}")
        # Логируем текущие значения
        cur = conn.cursor()
        cur.execute("SELECT api_id, api_hash, phone FROM child_config WHERE id = 1")
        db_row = cur.fetchone()
        if db_row:
            logger.error(f"Текущие значения в БД:")
            logger.error(f"  api_id: {db_row['api_id']} (тип: {type(db_row['api_id']).__name__})")
            logger.error(f"  api_hash: {'заполнен' if db_row['api_hash'] else 'пусто'}")
            logger.error(f"  phone: {'заполнен' if db_row['phone'] else 'пусто'}")
        raise RuntimeError(f"Сначала заполните API ID, API Hash и номер телефона в настройках")

    # Если дошли сюда, все поля есть
    logger.info(f"✓ Все поля заполнены правильно, запускаем forwarder с mode={mode}")

    # Формируем команду
    cmd = [
        sys.executable,
        str(FORWARDER_PATH),
        "--mode", mode,
        "--api-id", str(api_id),
        "--api-hash", api_hash,
        "--phone", phone,
        "--backend", "http://localhost:8020",
        "--history", str(cfg.get("history_limit") or 0),
    ]

    if code:
        cmd += ["--code", code]

    forwarder_proc = subprocess.Popen(cmd, cwd=str(FORWARDER_PATH.parent))
    return f"started mode={mode}"


def forwarder_status() -> Dict:
    """Проверяет реальный статус forwarder"""
    global forwarder_proc
    if forwarder_proc is None:
        return {"running": False, "message": "Forwarder не запущен"}
    
    # Проверяем, работает ли процесс
    if forwarder_proc.poll() is None:
        # Процесс работает
        return {"running": True, "message": "Forwarder запущен и работает"}
    else:
        # Процесс завершился
        return_code = forwarder_proc.returncode
        forwarder_proc = None
        return {"running": False, "message": f"Forwarder остановлен (код выхода: {return_code})"}


# --- Telegram bot функции -------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

    keyboard = [
        [InlineKeyboardButton("📊 Открыть панель", web_app=WebAppInfo(url=MINI_APP_URL))],
        [InlineKeyboardButton("🚨 Последние угрозы", callback_data="threats")],
        [InlineKeyboardButton("⚡ Быстрый отчёт", callback_data="quick")],
    ]

    await update.message.reply_text(
        "Telegram Sentinel активирован!\n"
        "Мониторинг аккаунта ребёнка запущен.\n"
        "Используйте меню ниже.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # Обработка блокировки контакта
    if query.data and query.data.startswith("block_"):
        contact_id = int(query.data.split("_")[1])
        cur = conn.cursor()
        cur.execute("UPDATE contacts SET status = 'blocked' WHERE id = ?", (contact_id,))
        conn.commit()
        await query.edit_message_text("✅ Контакт заблокирован")
        return

    if query.data == "threats":
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(f"http://localhost:8020/api/threats") as resp:
                    threats = await resp.json()
                text = "🚨 Последние угрозы:\n"
                for t in threats[:5]:
                    ts = t.get("created_at", "")[:16]
                    text += f"• {t.get('contact_name', 'Контакт')} — {t.get('reason', 'Без причины')} ({ts})\n"
            except Exception:
                text = "Не удалось загрузить угрозы."
        await query.edit_message_text(text)

    elif query.data == "quick":
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(f"http://localhost:8020/api/stats") as resp:
                    stats = await resp.json()
                msg = (
                    "⚡ Быстрый отчёт\n"
                    f"Сообщений сегодня: {stats.get('messages_today', 0)}\n"
                    f"Активных контактов: {stats.get('active_contacts', 0)}\n"
                    f"Угроз сегодня: {stats.get('threats_today', 0)}\n"
                    f"Угроз за час: {stats.get('threats_last_hour', 0)}\n"
                    f"Блокировок: {stats.get('blocked_count', 0)}\n"
                    f"Уровень риска: {stats.get('risk_level', 'unknown')}"
                )
            except Exception:
                msg = "Не удалось получить данные от бэкенда."
        await context.bot.send_message(query.message.chat_id, msg)


async def threat_watcher():
    """Фоновая задача для оповещений в Telegram"""
    global bot_app
    if not bot_app or not PARENT_CHAT_ID:
        return

    last_id = None
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(f"http://localhost:8020/api/threats") as resp:
                    threats = await resp.json()

                if threats:
                    if last_id is None:
                        # Первый запуск - запоминаем последний ID, но не отправляем
                        last_id = threats[0].get("id") if threats else None
                    else:
                        fresh = []
                        for t in threats:
                            if t.get("id") == last_id:
                                break
                            fresh.append(t)

                        if fresh:
                            fresh.reverse()
                            for t in fresh:
                                contact_id = t.get('contact_id')
                                
                                # Проверяем, не заблокирован ли уже контакт
                                cur = conn.cursor()
                                cur.execute("SELECT status FROM contacts WHERE id = ?", (contact_id,))
                                contact_row = cur.fetchone()
                                if contact_row:
                                    contact_status = dict_from_row(contact_row).get("status")
                                    if contact_status == "blocked":
                                        logger.debug(f"Контакт {contact_id} уже заблокирован, пропускаем уведомление")
                                        continue
                                
                                contact_name = t.get('contact_name', 'Неизвестный')
                                username = t.get('username')
                                reason = t.get('reason', 'Высокий риск')
                                
                                # Формируем текст: Обнаружена угроза(вид) и юзернейм
                                username_text = f"@{username}" if username else "без username"
                                text = f"Обнаружена угроза({reason}) и {username_text}"
                                
                                # Создаем кнопку блокировки
                                from telegram import InlineKeyboardButton, InlineKeyboardMarkup
                                keyboard = InlineKeyboardMarkup([[
                                    InlineKeyboardButton("⛔ Заблокировать", callback_data=f"block_{contact_id}")
                                ]])
                                
                                try:
                                    await bot_app.bot.send_message(
                                        chat_id=PARENT_CHAT_ID, 
                                        text=text,
                                        reply_markup=keyboard
                                    )
                                    logger.info(f"✓ Уведомление отправлено в Telegram: {text}")
                                except Exception as e:
                                    logger.error(f"✗ Ошибка отправки уведомления в Telegram: {e}")
                            
                            # Обновляем last_id только после успешной отправки всех уведомлений
                            if threats:
                                last_id = threats[0].get("id")

                await asyncio.sleep(5)
            except Exception:
                await asyncio.sleep(5)


async def start_bot():
    """Запуск Telegram бота"""
    global bot_app

    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE" or not BOT_TOKEN:
        print("⚠️  Telegram бот не настроен. Укажите BOT_TOKEN в telegram-bot/config.py")
        return

    try:
        bot_app = Application.builder().token(BOT_TOKEN).build()
        bot_app.add_handler(CommandHandler("start", start))
        bot_app.add_handler(CallbackQueryHandler(handle_callback))

        await bot_app.initialize()
        await bot_app.start()

        # Запуск polling с обработкой конфликтов
        try:
            await bot_app.updater.start_polling(
                drop_pending_updates=True,  # Игнорируем старые обновления
                allowed_updates=["message", "callback_query"]  # Только нужные типы
            )
        except Conflict as conflict_error:
            # Если уже запущен другой экземпляр бота, просто логируем
            logger.warning(f"⚠️  Другой экземпляр бота уже запущен: {conflict_error}")
            print("⚠️  Внимание: Другой экземпляр бота уже запущен.")
            print("   Этот экземпляр будет работать в режиме отправки сообщений.")
            print("   Убедитесь, что запущен только один экземпляр сервера.")
        except Exception as poll_error:
            logger.error(f"❌ Ошибка запуска polling: {poll_error}")
            raise

        # Запуск фоновой задачи для оповещений
        if PARENT_CHAT_ID:
            asyncio.create_task(threat_watcher())

        print("🤖 Telegram бот запущен")
    except Exception as e:
        logger.error(f"❌ Ошибка запуска бота: {e}")
        print(f"❌ Ошибка запуска бота: {e}")
        import traceback
        traceback.print_exc()


async def stop_bot():
    """Остановка Telegram бота"""
    global bot_app
    if bot_app:
        try:
            # Проверяем, запущен ли бот перед остановкой
            if bot_app.running:
                await bot_app.stop()
            await bot_app.shutdown()
        except Exception as e:
            logger.warning(f"Ошибка при остановке бота (возможно уже остановлен): {e}")
        finally:
            bot_app = None


# --- API эндпоинты --------------------------------------------------------
@app.options("/{path:path}")
async def options_handler(path: str):
    """Обработчик OPTIONS запросов для CORS"""
    from fastapi.responses import Response
    return Response(
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS, HEAD",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Max-Age": "3600",
        }
    )

@app.options("/api/{path:path}")
async def api_options_handler(path: str):
    """OPTIONS для API"""
    from fastapi.responses import Response
    return Response(
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Max-Age": "3600",
        }
    )

@app.get("/")
async def serve_index():
    """Главная страница мини-приложения"""
    static_dir = ROOT / "backend" / "static"
    if not static_dir.exists():
        static_dir = ROOT / "mini-app"
    index_path = static_dir / "index.html"
    if not index_path.exists():
        return {"error": "index.html not found"}
    return FileResponse(
        str(index_path),
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        }
    )


@app.get("/app.js")
async def serve_app_js():
    """JavaScript файл мини-приложения"""
    static_dir = ROOT / "backend" / "static"
    if not static_dir.exists():
        static_dir = ROOT / "mini-app"
    js_path = static_dir / "app.js"
    if js_path.exists():
        return FileResponse(
            str(js_path),
            media_type="application/javascript",
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, OPTIONS",
                "Access-Control-Allow-Headers": "*",
            }
        )
    return {"error": "app.js not found"}, 404


@app.get("/styles.css")
async def serve_styles_css():
    """CSS файл мини-приложения"""
    static_dir = ROOT / "backend" / "static"
    if not static_dir.exists():
        static_dir = ROOT / "mini-app"
    css_path = static_dir / "styles.css"
    if css_path.exists():
        return FileResponse(
            str(css_path),
            media_type="text/css",
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, OPTIONS",
                "Access-Control-Allow-Headers": "*",
            }
        )
    return {"error": "styles.css not found"}, 404


@app.get("/favicon.ico")
async def favicon():
    """Обработчик favicon"""
    from fastapi.responses import Response
    return Response(content=b"", media_type="image/x-icon")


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

    # Уровень риска
    if threats_today >= 5 or threats_last_hour >= 2:
        risk_level = "high"
    elif threats_today >= 2:
        risk_level = "medium"
    else:
        risk_level = "low"

    # Топ контактов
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
    
    # Проверяем наличие колонки username
    cur.execute("PRAGMA table_info(contacts)")
    columns = [col[1] for col in cur.fetchall()]
    has_username = "username" in columns
    
    if has_username:
        cur.execute(
            """
            SELECT id, tg_id, name, phone, username, country, threat_score, status, reason, last_message_time, 
                   last_file, last_message_text, messages_today,
                   common_chats, is_mutual_contact, suspicious_groups, repeat_broadcast, 
                   adds_without_consent, first_message_ad, leaves_after_post
            FROM contacts
            ORDER BY threat_score DESC
            """
        )
    else:
        cur.execute(
            """
            SELECT id, tg_id, name, phone, country, threat_score, status, reason, last_message_time, 
                   last_file, last_message_text, messages_today,
                   common_chats, is_mutual_contact, suspicious_groups, repeat_broadcast, 
                   adds_without_consent, first_message_ad, leaves_after_post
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

    return contacts


@app.get("/api/threats")
async def get_threats():
    cur = conn.cursor()
    # Проверяем наличие колонки username
    cur.execute("PRAGMA table_info(contacts)")
    columns = [col[1] for col in cur.fetchall()]
    has_username = "username" in columns
    
    if has_username:
        cur.execute("""
            SELECT t.id, t.contact_id, t.contact_name, t.reason, t.created_at, c.username 
            FROM threats t 
            LEFT JOIN contacts c ON t.contact_id = c.id 
            ORDER BY t.created_at DESC LIMIT 50
        """)
        rows = cur.fetchall()
        threats = []
        for row in rows:
            threat = dict_from_row(row)
            threats.append(threat)
        return threats
    else:
        # Если колонки нет, используем старый запрос и получаем username отдельно
        cur.execute("SELECT id, contact_id, contact_name, reason, created_at FROM threats ORDER BY created_at DESC LIMIT 50")
        rows = cur.fetchall()
        threats = []
        for row in rows:
            threat = dict_from_row(row)
            # Пытаемся получить username отдельным запросом (если колонка появится позже)
            try:
                cur2 = conn.cursor()
                cur2.execute("SELECT username FROM contacts WHERE id = ?", (threat["contact_id"],))
                username_row = cur2.fetchone()
                if username_row and hasattr(username_row, "get"):
                    threat["username"] = username_row.get("username")
                elif username_row:
                    threat["username"] = username_row[0] if len(username_row) > 0 else None
                else:
                    threat["username"] = None
            except:
                threat["username"] = None
            threats.append(threat)
        return threats


@app.post("/api/block/{contact_id}")
async def block_contact(contact_id: int):
    try:
        cur = conn.cursor()
        
        # Проверяем наличие колонки username
        cur.execute("PRAGMA table_info(contacts)")
        columns = [col[1] for col in cur.fetchall()]
        has_username = "username" in columns
        
        # Запрашиваем данные в зависимости от наличия колонки
        if has_username:
            cur.execute("SELECT id, name, username FROM contacts WHERE id = ?", (contact_id,))
        else:
            cur.execute("SELECT id, name FROM contacts WHERE id = ?", (contact_id,))
        
        row = cur.fetchone()

        if not row:
            return {"status": "not_found", "contact_id": contact_id}

        # Преобразуем row в dict для удобства
        row_dict = dict_from_row(row)
        
        cur.execute("UPDATE contacts SET status = 'blocked' WHERE id = ?", (contact_id,))
        conn.commit()
        logger.info(f"✓ Контакт {contact_id} заблокирован в БД")

        # Получаем username если есть
        username = row_dict.get("username") if has_username else None
        
        threat = await add_threat(contact_id, row_dict["name"], "Ручная блокировка", username)
        return {"status": "blocked", "contact_id": contact_id, "alert": threat}
    except Exception as e:
        logger.exception(f"Ошибка при блокировке контакта {contact_id}: {e}")
        return {"status": "error", "error": str(e), "contact_id": contact_id}


@app.get("/api/settings")
async def get_settings():
    return current_settings().dict()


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
    """Сохранение конфигурации ребенка - исправленная версия"""
    cur = conn.cursor()

    logger.info(f"=== СОХРАНЕНИЕ КОНФИГУРАЦИИ ===")
    logger.info(f"Получены данные: {payload}")

    # Извлекаем значения с дефолтами
    api_id_raw = payload.get("api_id")
    api_hash_raw = payload.get("api_hash")
    phone_raw = payload.get("phone")
    history_limit_raw = payload.get("history_limit", 0)

    # Преобразуем api_id
    api_id = None
    if api_id_raw is not None:
        try:
            if isinstance(api_id_raw, str):
                api_id_raw = api_id_raw.strip()
                if api_id_raw:
                    api_id = int(api_id_raw)
            elif isinstance(api_id_raw, (int, float)):
                api_id = int(api_id_raw)
        except (ValueError, TypeError) as e:
            logger.warning(f"Ошибка преобразования api_id: {e}")
            api_id = None

    # Преобразуем api_hash
    api_hash = None
    if api_hash_raw is not None:
        if isinstance(api_hash_raw, str):
            api_hash = api_hash_raw.strip()
        else:
            api_hash = str(api_hash_raw).strip()

    # Преобразуем phone
    phone = None
    if phone_raw is not None:
        if isinstance(phone_raw, str):
            phone = phone_raw.strip()
        else:
            phone = str(phone_raw).strip()

    # Преобразуем history_limit
    history_limit = 0
    if history_limit_raw is not None:
        try:
            if isinstance(history_limit_raw, str):
                history_limit_raw = history_limit_raw.strip()
                if history_limit_raw:
                    history_limit = int(history_limit_raw)
            elif isinstance(history_limit_raw, (int, float)):
                history_limit = int(history_limit_raw)
        except (ValueError, TypeError):
            history_limit = 0

    logger.info(f"Обработанные значения: api_id={api_id}, api_hash={'***' if api_hash else None}, "
                f"phone={'***' if phone else None}, history_limit={history_limit}")

    # Сохраняем в БД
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
        (api_id, api_hash, phone, history_limit),
    )
    conn.commit()

    # Возвращаем сохраненные данные
    cur.execute("SELECT api_id, api_hash, phone, history_limit FROM child_config WHERE id = 1")
    saved_row = cur.fetchone()

    if saved_row:
        saved_cfg = dict_from_row(saved_row)
        logger.info(f"✓ Сохранено: api_id={saved_cfg.get('api_id')}, "
                    f"api_hash={'заполнен' if saved_cfg.get('api_hash') else 'пусто'}, "
                    f"phone={'заполнен' if saved_cfg.get('phone') else 'пусто'}")
        return {"ok": True, "config": saved_cfg}
    else:
        logger.error("✗ ОШИБКА: После сохранения запись не найдена!")
        return {"ok": False, "error": "Не удалось сохранить конфигурацию"}


@app.get("/api/child/debug")
async def debug_child_config():
    """Эндпоинт для отладки - показывает что реально в БД"""
    cur = conn.cursor()
    cur.execute("SELECT api_id, api_hash, phone, history_limit FROM child_config WHERE id = 1")
    row = cur.fetchone()
    
    if not row:
        return {"ok": False, "message": "Запись не найдена в БД", "db_row": None}
    
    db_data = dict_from_row(row)
    cfg = current_child_config()
    
    return {
        "ok": True,
        "db_row": {
            "api_id": db_data.get("api_id"),
            "api_id_type": type(db_data.get("api_id")).__name__ if db_data.get("api_id") is not None else "None",
            "api_hash": "***" if db_data.get("api_hash") else None,
            "api_hash_len": len(db_data.get("api_hash")) if db_data.get("api_hash") else 0,
            "phone": "***" if db_data.get("phone") else None,
            "phone_len": len(db_data.get("phone")) if db_data.get("phone") else 0,
        },
        "current_config": {
            "api_id": cfg.get("api_id"),
            "api_id_type": type(cfg.get("api_id")).__name__ if cfg.get("api_id") is not None else "None",
            "api_hash": "заполнен" if cfg.get("api_hash") else "пусто",
            "phone": "заполнен" if cfg.get("phone") else "пусто",
        }
    }


@app.post("/api/child/request_code")
async def child_request_code():
    logger.info("=== ЗАПРОС КОДА ===")
    logger.info("Проверяем конфигурацию перед запросом кода...")
    
    try:
        msg = start_forwarder("request_code")
        logger.info(f"✓ Код успешно запрошен: {msg}")
        return {"ok": True, "message": msg}
    except RuntimeError as e:
        logger.error(f"✗ Ошибка запроса кода: {e}")
        # Показываем что реально в БД
        cfg = current_child_config()
        logger.error(f"✗ Текущая конфигурация: api_id={cfg.get('api_id')}, "
                    f"api_hash={'заполнен' if cfg.get('api_hash') else 'пусто'}, "
                    f"phone={'заполнен' if cfg.get('phone') else 'пусто'}")
        return {"ok": False, "error": str(e), "message": "Сначала заполните API ID, API Hash и номер телефона в настройках"}
    except Exception as e:
        logger.exception(f"✗ Неожиданная ошибка при запросе кода: {e}")
        return {"ok": False, "error": str(e), "message": f"Ошибка: {str(e)}"}


@app.post("/api/child/confirm_code")
async def child_confirm_code(body: Dict):
    code = body.get("code")
    if not code:
        return {"ok": False, "error": "code required", "message": "Укажите код из SMS"}
    try:
        msg = start_forwarder("code", code=str(code))
        return {"ok": True, "message": msg}
    except RuntimeError as e:
        return {"ok": False, "error": str(e), "message": "Сначала заполните API ID, API Hash и номер телефона в настройках"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.post("/api/child/start")
async def child_start():
    """Запуск forwarder в режиме мониторинга"""
    try:
        logger.info("🚀 Запрос на запуск forwarder...")
        msg = start_forwarder("run")
        logger.info(f"✓ Forwarder запущен: {msg}")
        return {"ok": True, "message": msg}
    except RuntimeError as e:
        logger.error(f"✗ Ошибка запуска forwarder: {e}")
        return {"ok": False, "error": str(e), "message": "Сначала заполните API ID, API Hash и номер телефона в настройках"}
    except Exception as e:
        logger.exception(f"✗ Неожиданная ошибка при запуске forwarder: {e}")
        return {"ok": False, "error": str(e)}


@app.post("/api/child/stop")
async def child_stop():
    kill_forwarder()
    return {"ok": True}


@app.get("/api/child/status")
async def child_status():
    return forwarder_status()


@app.get("/api/test/status")
async def test_status():
    """Проверка статуса тестового режима"""
    return {
        "force_alert_on_message": FORCE_ALERT_ON_MESSAGE,
        "message": "Каждое сообщение будет помечено как угроза" if FORCE_ALERT_ON_MESSAGE else "Обычный режим работы",
        "test_endpoint": "/api/test/message"
    }


# --- API для работы с детьми -------------------------------------------------
@app.get("/api/children")
async def get_children():
    """Получить список всех детей"""
    cur = conn.cursor()
    cur.execute("SELECT * FROM children ORDER BY created_at DESC")
    return [dict_from_row(r) for r in cur.fetchall()]


@app.post("/api/children")
async def add_child(payload: Dict):
    """Добавить нового ребенка"""
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO children (name, phone, tg_username, status)
        VALUES (?, ?, ?, ?)
        """,
        (
            payload.get("name"),
            payload.get("phone"),
            payload.get("tg_username"),
            payload.get("status", "active"),
        ),
    )
    conn.commit()
    child_id = cur.lastrowid
    cur.execute("SELECT * FROM children WHERE id = ?", (child_id,))
    return dict_from_row(cur.fetchone())


@app.put("/api/children/{child_id}")
async def update_child(child_id: int, payload: Dict):
    """Обновить данные ребенка"""
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE children SET
            name = COALESCE(?, name),
            phone = COALESCE(?, phone),
            tg_username = COALESCE(?, tg_username),
            status = COALESCE(?, status),
            last_seen = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            payload.get("name"),
            payload.get("phone"),
            payload.get("tg_username"),
            payload.get("status"),
            child_id,
        ),
    )
    conn.commit()
    cur.execute("SELECT * FROM children WHERE id = ?", (child_id,))
    row = cur.fetchone()
    if not row:
        return {"error": "Child not found"}, 404
    return dict_from_row(row)


@app.delete("/api/children/{child_id}")
async def delete_child(child_id: int):
    """Удалить ребенка"""
    cur = conn.cursor()
    cur.execute("DELETE FROM children WHERE id = ?", (child_id,))
    conn.commit()
    return {"ok": True, "deleted_id": child_id}


@app.post("/api/test/message")
async def test_message():
    """Тестовый эндпоинт для проверки функционала - создает тестовое сообщение как угрозу"""
    test_payload = IngestMessage(
        peer_id="test_12345",
        name="Тестовый контакт",
        phone="+7 900 000-00-00",
        country="Россия",
        text="Тестовое сообщение для проверки",
        timestamp=datetime.now(),
        chat_title="Тестовый чат",
        is_group=False,
    )
    
    # Используем ту же логику что и в ingest
    cur = conn.cursor()
    ts = test_payload.timestamp
    
    # Ищем или создаем контакт
    cur.execute("SELECT * FROM contacts WHERE tg_id = ? LIMIT 1", (test_payload.peer_id,))
    row = cur.fetchone()
    
    if row:
        contact_id = row["id"]
        contact = dict_from_row(row)
    else:
        cur.execute(
            """
            INSERT INTO contacts (tg_id, name, phone, country, account_age_days, threat_score, status, reason,
                                  last_message_time, last_file, last_message_text, messages_today,
                                  common_chats, is_mutual_contact, suspicious_groups, repeat_broadcast, 
                                  adds_without_consent, first_message_ad, leaves_after_post)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                test_payload.peer_id,
                test_payload.name,
                test_payload.phone,
                test_payload.country,
                30, 0, "safe", None,
                ts, "", test_payload.text,
                1, 0, 1, json.dumps([]),
                0, 0, 0, 0,
            ),
        )
        conn.commit()
        contact_id = cur.lastrowid
        cur.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,))
        contact = dict_from_row(cur.fetchone())
    
    # Обновляем контакт
    contact.update({
        "last_message_time": ts,
        "last_message_text": test_payload.text,
    })
    
    cur.execute(
        """
        UPDATE contacts SET
            last_message_time = ?, last_message_text = ?
        WHERE id = ?
        """,
        (contact["last_message_time"], contact["last_message_text"], contact_id),
    )
    conn.commit()
    
    # Скоринг
    settings = current_settings()
    threat = calculate_threat(contact, sensitivity=settings.sensitivity)
    contact["threat_score"] = threat["threat_score"]
    contact["status"] = threat["status"]
    contact["reason"] = "; ".join(threat["signals"]) or contact.get("reason")
    
    # ВАЖНО: Принудительно делаем угрозой
    if FORCE_ALERT_ON_MESSAGE:
        contact["status"] = "danger"
        contact["reason"] = contact.get("reason") or "Тестовое уведомление (FORCE_ALERT_ON_MESSAGE)"
        contact["threat_score"] = 100
    
    cur.execute(
        """
        UPDATE contacts SET threat_score = ?, status = ?, reason = ?, messages_today = messages_today + 1
        WHERE id = ?
        """,
        (contact["threat_score"], contact["status"], contact["reason"], contact_id),
    )
    conn.commit()
    
    # Сохранение сообщения
    cur.execute("INSERT INTO messages (contact_id, sent_at) VALUES (?, ?)", (contact_id, ts))
    conn.commit()
    
    # Алерт при опасности
    if contact["status"] == "danger":
        threat_alert = await add_threat(contact_id, contact["name"], contact.get("reason") or "Высокий риск", contact.get("username"))
        return {
            "ok": True,
            "message": "Тестовое сообщение создано как угроза",
            "contact_id": contact_id,
            "status": contact["status"],
            "score": contact["threat_score"],
            "alert": threat_alert,
            "force_alert_enabled": FORCE_ALERT_ON_MESSAGE
        }
    
    return {
        "ok": True,
        "message": "Тестовое сообщение создано",
        "contact_id": contact_id,
        "status": contact["status"],
        "score": contact["threat_score"],
        "force_alert_enabled": FORCE_ALERT_ON_MESSAGE
    }


@app.post("/api/ingest")
async def ingest_message(payload: IngestMessage):
    """Получение сообщения от forwarder"""
    logger.info(f"📨 Получено сообщение от forwarder: {payload.name} ({payload.peer_id})")
    logger.debug(f"Детали: text={payload.text[:50] if payload.text else None}, "
                f"file={payload.file_name}, timestamp={payload.timestamp}")
    
    cur = conn.cursor()
    ts = payload.timestamp

    # Поиск контакта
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
            INSERT INTO contacts (tg_id, name, phone, username, country, account_age_days, threat_score, status, reason,
                                  last_message_time, last_file, last_message_text, messages_today,
                                  common_chats, is_mutual_contact, suspicious_groups, repeat_broadcast, 
                                  adds_without_consent, first_message_ad, leaves_after_post)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.peer_id,
                payload.name or "Неизвестный",
                payload.phone,
                payload.username,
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

    # Обновление контакта
    contact.update({
        "tg_id": payload.peer_id or contact.get("tg_id"),
        "name": payload.name or contact.get("name"),
        "phone": payload.phone or contact.get("phone"),
        "username": payload.username or contact.get("username"),
        "country": payload.country or contact.get("country"),
        "last_message_time": ts,
        "last_message_text": payload.text or contact.get("last_message_text"),
        "last_file": payload.file_name or contact.get("last_file"),
        "common_chats": payload.common_chats or contact.get("common_chats") or 0,
        "repeat_broadcast": int(payload.repeat_broadcast),
        "adds_without_consent": int(payload.adds_without_consent),
        "first_message_ad": int(payload.first_message_ad),
        "leaves_after_post": int(payload.leaves_after_post),
    })

    cur.execute(
        """
        UPDATE contacts SET
            tg_id = COALESCE(?, tg_id), 
            name = COALESCE(?, name), 
            phone = COALESCE(?, phone), 
            username = COALESCE(?, username), 
            country = COALESCE(?, country),
            last_message_time = ?,
            last_message_text = COALESCE(?, last_message_text),
            last_file = COALESCE(?, last_file),
            common_chats = COALESCE(?, common_chats),
            repeat_broadcast = ?,
            adds_without_consent = ?,
            first_message_ad = ?,
            leaves_after_post = ?
        WHERE id = ?
        """,
        (
            contact["tg_id"], contact["name"], contact["phone"], contact.get("username"), contact["country"],
            contact["last_message_time"], contact["last_message_text"], contact["last_file"],
            contact["common_chats"], contact["repeat_broadcast"], contact["adds_without_consent"],
            contact["first_message_ad"], contact["leaves_after_post"], contact_id,
        ),
    )
    conn.commit()

    # Проверяем, не заблокирован ли контакт - если заблокирован, не обрабатываем
    # ВАЖНО: Для записи видео блокировка временно отключена
    # if contact.get("status") == "blocked":
    #     logger.info(f"Контакт {contact_id} заблокирован, пропускаем обработку сообщения")
    #     return {"ok": True, "contact_id": contact_id, "status": "blocked", "message": "Контакт заблокирован"}

    # Скоринг
    settings = current_settings()
    threat = calculate_threat(contact, sensitivity=settings.sensitivity)
    contact["threat_score"] = threat["threat_score"]
    contact["status"] = threat["status"]
    contact["reason"] = "; ".join(threat["signals"]) or contact.get("reason")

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

    # Сохранение сообщения
    cur.execute("INSERT INTO messages (contact_id, sent_at) VALUES (?, ?)", (contact_id, ts))
    conn.commit()

    # Алерт при опасности
    if contact["status"] == "danger":
        logger.info(f"🚨 УГРОЗА ОБНАРУЖЕНА: {contact['name']} - {contact.get('reason') or 'Высокий риск'}")
        logger.info(f"   Контакт ID: {contact_id}, Уровень угрозы: {contact['threat_score']}/100")
        username = contact.get("username")
        threat_result = await add_threat(contact_id, contact["name"], contact.get("reason") or "Высокий риск", username)
        logger.info(f"✓ Угроза сохранена в БД: ID={threat_result.get('contact_id')}, reason={threat_result.get('reason')}")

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


# --- Запуск приложения ----------------------------------------------------
@app.on_event("startup")
async def startup_event():
    """Запуск при старте сервера"""
    init_db()
    asyncio.create_task(start_bot())


@app.on_event("shutdown")
async def shutdown_event():
    """Очистка при завершении"""
    kill_forwarder()
    await stop_bot()
    if conn:
        conn.close()


# --- Точка входа ----------------------------------------------------------
if __name__ == "__main__":
    import uvicorn


    # Проверяем наличие статических файлов
    static_dir = ROOT / "backend" / "static"
    mini_app_dir = ROOT / "mini-app"
    if static_dir.exists():
        print(f"📁 Статика: {static_dir}")
    elif mini_app_dir.exists():
        print(f"📁 Статика: {mini_app_dir}")
    else:
        print("⚠️  Статические файлы не найдены!")

    print("🚀 Запуск объединенного сервера Telegram Sentinel...")
    print("🌐 API: http://localhost:8020")
    print("📱 Мини-приложение: http://localhost:8020")
    print("🤖 Telegram бот: интегрирован в сервер")

    uvicorn.run(app, host="0.0.0.0", port=8020, log_level="info")