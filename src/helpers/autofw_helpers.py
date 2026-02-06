import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple

from pyrogram.errors import FloodPremiumWait, FloodWait, UserBannedInChannel

from src.config import AUTOFW_STATUS, BLACKLIST_GCAST, ctx
from src.logs import logger

from .tools_helpers import Tools


@dataclass
class ForwardResult:
    success: bool
    error_type: Optional[str] = None
    error_msg: Optional[str] = None


@dataclass
class SummaryResult:
    success: bool
    error_msg: Optional[str] = None


class AutoForwardHandler:
    def __init__(self):
        self.max_retries = 3
        self.default_delay = 300

    async def safe_forward(self, client, chat_id: int, chat_ids: List[int], message_ids: List[int]) -> ForwardResult:
        db_key = f"topic_{client.me.id}_{chat_id}"
        data_thread_id = await ctx.db.get_var(client.me.id, db_key)
        thread_id = int(data_thread_id["topic_id"]) if data_thread_id else None

        try:
            await client.forward_messages(chat_id, chat_ids, message_ids=message_ids, message_thread_id=thread_id)
            await asyncio.sleep(3)
            return ForwardResult(success=True)

        except (FloodWait, FloodPremiumWait) as e:
            logger.warning(f"FloodWait AutoFw {client.me.id} {e.value}s on chat {chat_id}")
            await asyncio.sleep(e.value)
            try:
                return await self.safe_forward(client, chat_id, chat_ids, message_ids)
            except Exception as retry_err:
                return ForwardResult(
                    success=False,
                    error_type="FloodWaitRetryFailed",
                    error_msg=str(retry_err),
                )

        except UserBannedInChannel:
            return ForwardResult(
                success=False,
                error_type="UserBannedInChannel",
                error_msg=f"Banned in chat {chat_id}",
            )

        except Exception as e:
            error_name = type(e).__name__
            return ForwardResult(success=False, error_type=error_name, error_msg=str(e))

    async def send_summary_with_retry(self, client, summary: str) -> SummaryResult:
        for attempt in range(self.max_retries):
            try:
                await client.send_message("me", summary)
                return SummaryResult(success=True)

            except FloodWait as e:
                logger.warning(f"FloodWait saat kirim summary, attempt {attempt + 1}/{self.max_retries}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(e.value)
                else:
                    return SummaryResult(success=False, error_msg=f"FloodWait: {e.value}s")

            except Exception as e:
                error_msg = f"{type(e).__name__}: {str(e)}"
                logger.error(f"Gagal kirim summary attempt {attempt + 1}/{self.max_retries}: {error_msg}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2)
                else:
                    return SummaryResult(success=False, error_msg=error_msg)

        return SummaryResult(success=False, error_msg="Max retries exceeded")

    async def get_forward_config(self, client) -> Tuple[int, str]:
        delay = await ctx.db.get_var(client.me.id, "DELAY_AUTOFW")
        delay = int(delay) if delay else self.default_delay

        link = await ctx.db.get_var(client.me.id, "AUTOFW_GCAST_TEXT")
        if not link:
            logger.warning(f"No AUTOFW_GCAST_TEXT found for {client.me.id}")
            await ctx.db.remove_var(client.me.id, "AUTOFW")
            if client.me.id in AUTOFW_STATUS:
                AUTOFW_STATUS.remove(client.me.id)
            return

        return delay, link

    async def get_blacklist(self, client) -> Set[int]:
        user_blacklist = set(await ctx.db.get_list_from_var(client.me.id, "BLACKLIST_GCAST") or [])
        return user_blacklist | set(BLACKLIST_GCAST)

    async def update_statistics(self, client, done: int, group: int):
        await ctx.db.set_var(client.me.id, "ROUNDSFW", done)
        await ctx.db.set_var(client.me.id, "SUCCESFW_GROUP", group)
        await ctx.db.set_var(client.me.id, "LAST_TIME_FW", datetime.utcnow().timestamp())

    async def build_summary_message(self, client, done: int, group: int, failed: int, error_details: Dict) -> str:

        delay = await ctx.db.get_var(client.me.id, "DELAY_AUTOFW")
        delay = int(delay) if delay else self.default_delay

        summary = (
            f"<b><i>{client.warn}AUTOFW Done\n"
            f"{client.sukses}Berhasil : {group} Chat\n"
            f"{client.gagal}Gagal : {failed} Chat\n"
        )

        if error_details:
            summary += f"\n{client.block}<b>Detail Error:</b>\n"
            for error_type, count in error_details.items():
                summary += f"  • {error_type}: {count}x\n"

        summary += f"\n{client.msg}Putaran Ke-{done}\n{client.uptime} Delay {delay} detik</i></b>"

        return summary

    async def handle_summary_failure(self, client, done: int, group: int, failed: int, send_error: str):
        logger.error(f"❌ GAGAL kirim summary ke 'me' untuk {client.me.id}: {send_error}")

        error_notif = (
            f"<b>{client.warn}AutoFW Error Report</b>\n\n"
            f"Putaran: {done}\n"
            f"Berhasil: {group} | Gagal: {failed}\n\n"
            f"<b>{client.gagal}Gagal mengirim summary:</b>\n{send_error}\n\n"
            f"AutoFW masih berjalan."
        )

        try:
            await client.send_message("me", error_notif)
        except Exception as e:
            logger.critical(f"‼️ CRITICAL: Tidak bisa kirim pesan apapun ke 'me': {e}")
            await self.stop_auto_forward(client)

    async def stop_auto_forward(self, client):
        await ctx.db.remove_var(client.me.id, "AUTOFW")
        if client.me.id in AUTOFW_STATUS:
            AUTOFW_STATUS.remove(client.me.id)

    async def process_forward_round(self, client) -> bool:
        try:
            delay, link = await self.get_forward_config(client)
        except ValueError:
            return False

        logger.info(f"🔁 Running AutoFW for {client.me.id}")
        chat_ids, message_ids = Tools.get_link(link)

        done = await ctx.db.get_var(client.me.id, "ROUNDSFW") or 0
        group, failed = 0, 0
        error_details = {}

        blacklist = await self.get_blacklist(client)
        chats = await client.get_chat_id("group")

        for chat_id in chats:
            if client.me.id not in AUTOFW_STATUS:
                break
            if chat_id in blacklist:
                continue

            result = await self.safe_forward(client, chat_id, chat_ids, message_ids)

            if result.success:
                group += 1
            else:
                failed += 1
                error_type = result.error_type or "Unknown"
                error_details[error_type] = error_details.get(error_type, 0) + 1

        done += 1
        await self.update_statistics(client, done, group)
        summary = await self.build_summary_message(client, done, group, failed, error_details)
        summary_result = await self.send_summary_with_retry(client, summary)
        if not summary_result.success:
            await self.handle_summary_failure(client, done, group, failed, summary_result.error_msg)

        await asyncio.sleep(delay)
        return True

    async def send_forward(self, client):
        while client.me.id in AUTOFW_STATUS:
            try:
                await self.process_forward_round(client)
            except Exception as e:
                logger.error(f"Error in send_forward for {client.me.id}: {e}")
                await asyncio.sleep(10)

    async def start_auto_forward(self):
        for user_id in ctx.session.get_list():
            client = ctx.session.get_session(user_id)
            if not client:
                continue

            if not await ctx.db.get_var(client.me.id, "AUTOFW"):
                continue

            if client.me.id in AUTOFW_STATUS:
                continue

            last_time = await ctx.db.get_var(client.me.id, "LAST_TIME_FW") or 0
            delay = await ctx.db.get_var(client.me.id, "DELAY_AUTOFW")
            delay = int(delay) if delay else self.default_delay

            now = datetime.utcnow().timestamp()
            elapsed = now - last_time

            if elapsed < delay:
                continue

            AUTOFW_STATUS.append(client.me.id)
            await ctx.task_manager.create_task(self.send_forward(client), name=f"autofw_{client.me.id}")


@ctx.schedule.cron("*/30 * * * *")
async def _():
    auto_forward_handler = AutoForwardHandler()
    await auto_forward_handler.start_auto_forward()
