import asyncio
import logging
import signal
import os
from typing import Dict, List, Optional

import aiohttp
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo, MenuButtonWebApp
from telegram.error import Conflict, TimedOut, NetworkError
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from config import BACKEND_API, BOT_TOKEN, MINI_APP_URL

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("telegram-sentinel-bot")

_stop_event = asyncio.Event()


async def fetch_json(session: aiohttp.ClientSession, path: str) -> Dict:
    url = f"{BACKEND_API}{path}"
    try:
        async with session.get(url, timeout=5) as response:
            response.raise_for_status()
            return await response.json()
    except Exception as e:
        logger.error(f"Ошибка при запросе {url}: {e}")
        raise


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mini_app_url = MINI_APP_URL
    keyboard = []
    if mini_app_url:
        keyboard.append([
            InlineKeyboardButton(
                "📊 Открыть панель",
                web_app=WebAppInfo(url=mini_app_url)
            )
        ])
    keyboard.extend([
        [InlineKeyboardButton("🚨 Последние угрозы", callback_data="threats")],
        [InlineKeyboardButton("⚡ Быстрый отчёт", callback_data="quick")],
    ])
    await update.message.reply_text(
        "Telegram Sentinel активирован!\n"
        "Система защиты от угроз запущена.\n"
        "Используйте меню ниже." + (f"\n\nWebApp URL: {mini_app_url}" if mini_app_url else ""),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Используйте команды из меню.")


def format_threats(threats: List[Dict]) -> str:
    if not threats:
        return "Угрозы не обнаружены."
    lines = []
    for item in threats[:5]:
        ts = item.get("created_at", "")[:16]
        lines.append(f"• {item.get('contact_name', 'Контакт')} — {item.get('reason', 'Без причины')} ({ts})")
    return "\n".join(lines)


async def send_quick_report(chat_id: int, context: ContextTypes.DEFAULT_TYPE):
    async with aiohttp.ClientSession() as session:
        try:
            stats = await fetch_json(session, "/api/stats")
            threats = await fetch_json(session, "/api/threats")
        except Exception as exc:
            logger.exception("Failed to fetch report: %s", exc)
            await context.bot.send_message(chat_id, "Не удалось получить данные от бэкенда.")
            return

    msg = (
        "⚡ Быстрый отчёт\n"
        f"Сообщений сегодня: {stats.get('messages_today', 0)}\n"
        f"Активных контактов: {stats.get('active_contacts', 0)}\n"
        f"Угроз сегодня: {stats.get('threats_today', 0)}\n"
        f"Угроз за час: {stats.get('threats_last_hour', 0)}\n"
        f"Блокировок: {stats.get('blocked_count', 0)}\n"
        f"Уровень риска: {stats.get('risk_level', 'unknown')}\n\n"
        "Последние угрозы:\n"
        f"{format_threats(threats)}"
    )
    await context.bot.send_message(chat_id, msg)


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "threats":
        async with aiohttp.ClientSession() as session:
            try:
                threats = await fetch_json(session, "/api/threats")
                text = "🚨 Последние угрозы:\n" + format_threats(threats)
            except Exception:
                text = "Не удалось загрузить угрозы."
        await query.edit_message_text(text)
    elif query.data == "quick":
        await send_quick_report(query.message.chat_id, context)


async def post_init(application: Application):
    await application.bot.set_my_commands([
        ("start", "Приветствие и кнопки"),
        ("dashboard", "Открыть панель"),
        ("report", "Быстрый отчёт"),
    ])
    if MINI_APP_URL:
        try:
            await application.bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text="📊 TeleSafe", web_app=WebAppInfo(url=MINI_APP_URL))
            )
            logger.info("Menu button WebApp URL set to: %s", MINI_APP_URL)
        except Exception as e:
            logger.warning("Failed to set menu button: %s", e)
    logger.info("Бот инициализирован и готов к работе")


async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_quick_report(update.effective_chat.id, context)


def handle_shutdown(signum, frame, app, loop):
    logger.info(f"Получен сигнал {signum}, завершаю бота...")
    async def shutdown():
        if app.updater and app.updater.running:
            await app.updater.stop()
        await app.stop()
        await app.shutdown()
        logger.info("Бот корректно завершен")
    asyncio.run_coroutine_threadsafe(shutdown(), loop)
    loop.call_soon_threadsafe(loop.stop)


async def main():
    # Настройка таймаутов для подключения к Telegram API
    builder = Application.builder().token(BOT_TOKEN).post_init(post_init)
    
    # Увеличиваем таймауты для запросов
    try:
        from telegram.request import HTTPXRequest
        request = HTTPXRequest(connect_timeout=30.0, read_timeout=30.0, write_timeout=30.0)
        builder = builder.request(request)
    except Exception as e:
        logger.warning(f"Не удалось настроить таймауты через HTTPXRequest: {e}")
    
    app = builder.build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("dashboard", dashboard))
    app.add_handler(CommandHandler("report", report_command))
    app.add_handler(CallbackQueryHandler(handle_callback))
    try:
        # Retry логика для инициализации
        max_retries = 3
        retry_delay = 5
        for attempt in range(max_retries):
            try:
                logger.info(f"Попытка инициализации бота ({attempt + 1}/{max_retries})...")
                await app.initialize()
                logger.info("Бот успешно инициализирован")
                break
            except (TimedOut, NetworkError) as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Таймаут при инициализации (попытка {attempt + 1}/{max_retries}). Повтор через {retry_delay} сек...")
                    await asyncio.sleep(retry_delay)
                else:
                    logger.error(f"Не удалось инициализировать бота после {max_retries} попыток: {e}")
                    logger.error("Проверьте интернет-соединение и доступность Telegram API")
                    return
            except Exception as e:
                logger.error(f"Ошибка инициализации бота: {e}")
                return
        
        await app.start()
        logger.info("Бот запущен, начинаю polling...")
        async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE):
            err = getattr(context, "error", None)
            if isinstance(err, Conflict):
                logger.error("409 Conflict: бот уже запущен где-то ещё. Остановите другие экземпляры и перезапустите.")
                _stop_event.set()
            elif isinstance(err, (TimedOut, NetworkError)):
                logger.warning(f"Таймаут/ошибка сети при обработке обновления: {err}")
        app.add_error_handler(on_error)
        updater = app.updater
        if updater:
            try:
                # Настройка таймаутов через request
                if hasattr(updater, 'request'):
                    updater.request.connect_timeout = 30
                    updater.request.read_timeout = 30
                    updater.request.write_timeout = 30
                await updater.start_polling(
                    poll_interval=1.0,
                    timeout=20,
                    bootstrap_retries=3
                )
            except Conflict:
                logger.error("409 Conflict: бот уже запущен где-то ещё. Остановите другие экземпляры и перезапустите.")
                return
            except (TimedOut, NetworkError) as e:
                logger.error(f"Ошибка сети при polling: {e}. Проверьте интернет-соединение.")
                return
        while not _stop_event.is_set():
            await asyncio.sleep(1)
        return
    except asyncio.CancelledError:
        logger.info("Получен запрос на отмену")
    except KeyboardInterrupt:
        logger.info("Получен Ctrl+C")
    finally:
        logger.info("Завершаю бота...")
        try:
            if updater and updater.running:
                await updater.stop()
            await app.stop()
            await app.shutdown()
        except Exception as e:
            logger.error(f"Ошибка при завершении: {e}")
        logger.info("Бот завершен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Программа завершена пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)