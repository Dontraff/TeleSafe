import asyncio
import logging
import signal
from typing import Dict, List, Optional

import aiohttp
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from config import BACKEND_API, BOT_TOKEN, MINI_APP_URL

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("telegram-sentinel-bot")


async def fetch_json(session: aiohttp.ClientSession, path: str) -> Dict:
    """Асинхронный запрос к бэкенду"""
    url = f"{BACKEND_API}{path}"
    try:
        async with session.get(url, timeout=5) as response:
            response.raise_for_status()
            return await response.json()
    except Exception as e:
        logger.error(f"Ошибка при запросе {url}: {e}")
        raise


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton(
                "📊 Открыть панель",
                web_app=WebAppInfo(url=MINI_APP_URL) if MINI_APP_URL.startswith("https://") else None,
                url=None if MINI_APP_URL.startswith("https://") else MINI_APP_URL,
            )
        ],
        [InlineKeyboardButton("🚨 Последние угрозы", callback_data="threats")],
        [InlineKeyboardButton("⚡ Быстрый отчёт", callback_data="quick")],
    ]
    await update.message.reply_text(
        "Telegram Sentinel активирован!\n"
        "Система защиты от угроз запущена.\n"
        "Используйте меню ниже.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("Открыть Mini App", web_app=WebAppInfo(url=MINI_APP_URL))]]
    await update.message.reply_text("Панель откроется внутри Telegram.", reply_markup=InlineKeyboardMarkup(keyboard))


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
    """Инициализация после запуска бота"""
    await application.bot.set_my_commands([
        ("start", "Приветствие и кнопки"),
        ("dashboard", "Открыть панель"),
        ("report", "Быстрый отчёт"),
    ])
    logger.info("Бот инициализирован и готов к работе")


async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_quick_report(update.effective_chat.id, context)


def handle_shutdown(signum, frame, app, loop):
    """Обработчик сигналов завершения"""
    logger.info(f"Получен сигнал {signum}, завершаю бота...")

    # Создаем задачу для корректного завершения
    async def shutdown():
        if app.updater and app.updater.running:
            await app.updater.stop()
        await app.stop()
        await app.shutdown()
        logger.info("Бот корректно завершен")

    # Запускаем завершение и останавливаем loop
    asyncio.run_coroutine_threadsafe(shutdown(), loop)
    loop.call_soon_threadsafe(loop.stop)


async def main():
    """Основная функция запуска бота"""
    # Создаем приложение
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

    # Добавляем обработчики
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("dashboard", dashboard))
    app.add_handler(CommandHandler("report", report_command))
    app.add_handler(CallbackQueryHandler(handle_callback))

    try:
        # Запускаем бота
        await app.initialize()
        await app.start()

        logger.info("Бот запущен, начинаю polling...")

        # Запускаем polling в отдельной задаче
        updater = app.updater
        if updater:
            await updater.start_polling()

        # Ждем бесконечно (до прерывания)
        while True:
            await asyncio.sleep(3600)  # Спим час и проверяем

    except asyncio.CancelledError:
        logger.info("Получен запрос на отмену")
    except KeyboardInterrupt:
        logger.info("Получен Ctrl+C")
    finally:
        # Корректное завершение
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
        # Запускаем главную функцию
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Программа завершена пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)