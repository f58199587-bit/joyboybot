import asyncio

from pyrogram import enums
from pyrogram.errors import (
    ChannelPrivate,
    FloodPremiumWait,
    FloodWait,
    PeerIdInvalid,
    UserBannedInChannel,
)
from pyrogram.raw.functions.messages import ReadMentions

from src.config import ctx
from src.logs import logger

CHAT_TYPES_MAP = {
    "READ_GC": {enums.ChatType.GROUP, enums.ChatType.SUPERGROUP},
    "READ_CH": {enums.ChatType.CHANNEL},
    "READ_US": {enums.ChatType.PRIVATE},
    "READ_BOT": {enums.ChatType.BOT},
    "READ_ALL": {
        enums.ChatType.GROUP,
        enums.ChatType.SUPERGROUP,
        enums.ChatType.CHANNEL,
        enums.ChatType.PRIVATE,
        enums.ChatType.BOT,
    },
    "READ_MENTION": {enums.ChatType.GROUP, enums.ChatType.SUPERGROUP},
}


read_semaphore = asyncio.Semaphore(10)


async def safe_read_history(client, chat_id):
    try:
        await client.read_chat_history(chat_id, max_id=0)
    except (ChannelPrivate, PeerIdInvalid, UserBannedInChannel):
        pass
    except (FloodWait, FloodPremiumWait) as e:
        await asyncio.sleep(e.value)

    except Exception:
        pass


async def safe_invoke_read_mentions(client, chat_id):
    try:
        await client.invoke(ReadMentions(peer=await client.resolve_peer(chat_id)))
    except (ChannelPrivate, PeerIdInvalid, UserBannedInChannel):
        pass
    except (FloodWait, FloodPremiumWait) as e:
        await asyncio.sleep(e.value)
    except Exception:
        pass


async def auto_read_worker(client):
    user_id = client.me.id

    while True:

        delay = await ctx.db.get_var(user_id, "TIME_READ") or 3600

        active_types = set()
        is_mention_active = False

        if await ctx.db.get_var(user_id, "READ_ALL"):
            active_types.update(CHAT_TYPES_MAP["READ_ALL"])
        else:
            if await ctx.db.get_var(user_id, "READ_GC"):
                active_types.update(CHAT_TYPES_MAP["READ_GC"])
            if await ctx.db.get_var(user_id, "READ_CH"):
                active_types.update(CHAT_TYPES_MAP["READ_CH"])
            if await ctx.db.get_var(user_id, "READ_US"):
                active_types.update(CHAT_TYPES_MAP["READ_US"])
            if await ctx.db.get_var(user_id, "READ_BOT"):
                active_types.update(CHAT_TYPES_MAP["READ_BOT"])

        if await ctx.db.get_var(user_id, "READ_MENTION"):
            is_mention_active = True

        if not active_types and not is_mention_active:
            await asyncio.sleep(600)
            continue

        async with read_semaphore:
            try:

                async for dialog in client.get_dialogs(limit=50):
                    chat_type = dialog.chat.type
                    chat_id = dialog.chat.id

                    if dialog.unread_messages_count == 0 and dialog.unread_mentions_count == 0:
                        continue

                    if chat_type in active_types and dialog.unread_messages_count > 0:
                        await safe_read_history(client, chat_id)
                        await asyncio.sleep(0.5)

                    if is_mention_active and dialog.unread_mentions_count > 0:
                        if chat_type in CHAT_TYPES_MAP["READ_MENTION"]:
                            await safe_invoke_read_mentions(client, chat_id)
                            await asyncio.sleep(0.5)

            except Exception as e:
                logger.error(f"Error auto_read for {user_id}: {e}")

        import random

        await asyncio.sleep(delay + random.randint(1, 60))


async def ReadUser():
    logger.info("✅ AutoRead System initialized.")

    clients = []
    for user_id in ctx.session.get_list():
        client = ctx.session.get_session(user_id)
        if client:
            clients.append(client)

    logger.info(f"Starting AutoRead tasks for {len(clients)} clients...")

    for client in clients:

        await ctx.task_manager.create_task(auto_read_worker(client), name=f"autoread_{client.me.id}")

        await asyncio.sleep(0.1)
