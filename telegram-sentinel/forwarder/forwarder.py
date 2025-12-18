import argparse
import asyncio
import logging
from datetime import datetime
import os
from pathlib import Path

import requests
from telethon import TelegramClient, events
from telethon.tl.types import Message

from config import API_ID, API_HASH, PHONE, BACKEND_API, HISTORY_LIMIT

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(message)s",
)
log = logging.getLogger("forwarder")


def build_payload(msg: Message):
    sender = msg.sender
    chat = msg.chat
    peer_id = None
    name = None
    phone = None
    chat_title = None
    is_group = False

    username = None
    if sender:
        peer_id = str(sender.id)
        name = (sender.first_name or "") + (" " + sender.last_name if sender.last_name else "")
        phone = getattr(sender, "phone", None)
        username = getattr(sender, "username", None)
    if chat:
        chat_title = getattr(chat, "title", None)
        is_group = bool(getattr(chat, "megagroup", False) or getattr(chat, "gigagroup", False) or getattr(chat, "broadcast", False))
        if not peer_id:
            peer_id = str(chat.id)
        if not name and chat_title:
            name = chat_title

    file_name = None
    if msg.file:
        file_name = msg.file.name or msg.file.ext or "file"

    return {
        "peer_id": peer_id,
        "name": name or "Неизвестный",
        "phone": phone,
        "username": username,
        "text": msg.message or "",
        "file_name": file_name,
        "timestamp": msg.date.isoformat(),
        "chat_title": chat_title,
        "is_group": is_group,
    }


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["run", "request_code", "code"], default="run")
    parser.add_argument("--code")
    parser.add_argument("--api-id", type=int)
    parser.add_argument("--api-hash")
    parser.add_argument("--phone")
    parser.add_argument("--backend")
    parser.add_argument("--history", type=int, default=None)
    args = parser.parse_args()

    api_id = args.api_id or API_ID
    api_hash = args.api_hash or API_HASH
    phone = args.phone or PHONE
    backend = args.backend or BACKEND_API
    history = args.history if args.history is not None else HISTORY_LIMIT

    assert api_id and api_hash and phone, "Заполните api_id/api_hash/phone"

    session_name = Path(__file__).with_name("session_child").as_posix()
    client = TelegramClient(session_name, api_id, api_hash)
    await client.connect()

    if args.mode == "request_code":
        await client.send_code_request(phone)
        print("[forwarder] Код отправлен на телефон")
        return

    if args.mode == "code":
        if not args.code:
            raise RuntimeError("Нужен --code для подтверждения")
        try:
            await client.sign_in(phone=phone, code=args.code)
            print("[forwarder] Авторизация по коду завершена")
        except Exception as e:
            # Если нужен пароль 2FA
            if "password" in str(e).lower() or "two" in str(e).lower():
                password = input("Введите пароль двухфакторной аутентификации: ").strip()
                await client.sign_in(password=password)
                print("[forwarder] Авторизация с паролем 2FA завершена")
            else:
                raise

    if not await client.is_user_authorized():
        raise RuntimeError("Сессия не авторизована, запустите в режиме --mode code")

    me = await client.get_me()
    log.info("Авторизован как %s", me.username or me.id)

    async def push(msg: Message):
        payload = build_payload(msg)
        try:
            resp = requests.post(f"{backend}/api/ingest", json=payload, timeout=5)
            resp.raise_for_status()
            log.info("-> %s [%s] (%s)", payload.get("name"), payload.get("peer_id"), resp.status_code)
        except Exception as exc:
            log.error("send failed: %s", exc)

    if history and history > 0:
        async for msg in client.iter_messages("me", limit=history):
            await push(msg)

    @client.on(events.NewMessage)
    async def handler(event):
        await push(event.message)

    log.info("Слушаю новые сообщения. Ctrl+C для выхода.")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())

