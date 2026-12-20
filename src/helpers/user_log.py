from html import escape

from pyrogram import filters
from pyrogram.handlers import EditedMessageHandler

from src.config.config import (
    USER_LOG_GROUP_ID,
    USER_LOG_SOURCE_GROUP_ID,
)
from src.logs import logger


def _user_info(message):
    user = getattr(message, "from_user", None)
    if user:
        name = user.first_name or "Tidak diketahui"
        return escape(name), user.id

    sender = getattr(message, "sender_chat", None)
    if sender:
        return escape(sender.title or "Channel"), sender.id

    return "Tidak tersedia", "Tidak tersedia"


def _chat_info(message):
    chat = getattr(message, "chat", None)
    if not chat:
        return "Tidak diketahui", "Tidak tersedia"

    return escape(chat.title or chat.first_name or "Grup"), chat.id


async def _send_event(client, message, activity):
    if not USER_LOG_GROUP_ID or not USER_LOG_SOURCE_GROUP_ID:
        return

    if not message or not getattr(message, "chat", None):
        return

    if message.chat.id != USER_LOG_SOURCE_GROUP_ID:
        return

    recipient, recipient_id = _chat_info(message)
    sender, sender_id = _user_info(message)
    message_id = getattr(message, "id", "Tidak tersedia")

    text = (
        "<b>#USER_LOG</b>\n\n"
        f"<b>Penerima:</b> {recipient}\n"
        f"<b>ID Penerima:</b> <code>{recipient_id}</code>\n"
        f"<b>Pengirim pesan:</b> {sender}\n"
        f"<b>ID Pengirim:</b> <code>{sender_id}</code>\n"
        f"<b>Aktivitas:</b> {activity}\n"
        f"<b>ID Pesan:</b> <code>{message_id}</code>"
    )

    try:
        await client.send_message(
            USER_LOG_GROUP_ID,
            text,
            parse_mode="html",
        )
        logger.info(
            "USER_LOG berhasil terkirim ke %s untuk pesan %s",
            USER_LOG_GROUP_ID,
            message_id,
        )
    except Exception as exc:
        logger.warning("USER_LOG gagal mengirim: %s", exc)


async def _edited_handler(client, message):
    chat_id = getattr(getattr(message, "chat", None), "id", None)
    message_id = getattr(message, "id", None)

    logger.info(
        "USER_LOG menerima edit: chat_id=%s message_id=%s",
        chat_id,
        message_id,
    )
    await _send_event(client, message, "Pesan diedit")


def register_user_log_handlers(client):
    if not USER_LOG_GROUP_ID or not USER_LOG_SOURCE_GROUP_ID:
        return

    source_filter = filters.chat(USER_LOG_SOURCE_GROUP_ID)

    client.add_handler(
        EditedMessageHandler(_edited_handler, source_filter),
        group=99,
    )
    logger.info("USER_LOG moderation handlers aktif.")
