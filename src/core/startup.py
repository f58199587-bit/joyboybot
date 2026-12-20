import asyncio

from pytgcalls import PyTgCalls

from src.config import (
    API_HASH,
    API_ID,
    BOT_NAME,
    DEFAULT_PREFIXES,
    WAJIB_JOIN,
    ctx,
    ubot_prefixes,
)
from src.helpers import HandlerRegistry, pytgcalls_registry
from src.helpers.user_log import register_user_log_handlers
from src.logs import logger

# from .active import session
from .clients import BaseClient


class UbotManager:

    def __init__(self):
        super().__init__()
        self.BATCH_SIZE = 25
        self.BATCH_DELAY = 5

    async def start_ubot(self, ubot_data: dict):
        ubot_id = int(ubot_data["name"])

        if ubot_id in ctx.session.get_list():
            logger.info(f"Userbot {ubot_id} sudah berjalan.")
            return ctx.session.get_session(ubot_id)
        try:
            client = BaseClient(
                name=str(ubot_id),
                api_id=API_ID,
                api_hash=API_HASH,
                session_string=ubot_data["session_string"],
                device_model=BOT_NAME,
                system_version="Arch Linux",
                app_version="v15.03.23",
                plugins={"root": "src.modules"},
            )
            await client.start()
            for chat in WAJIB_JOIN:
                try:
                    await client.join_chat(chat)
                except Exception:
                    pass
            ctx.session.add_session(client.me.id, client)
            client.group_call = PyTgCalls(client)
            pytgcalls_registry.apply_handlers(client.group_call)

            HandlerRegistry.attach_handlers(client)
            register_user_log_handlers(client)

            prefix = await ctx.db.get_pref(client.me.id)
            if not prefix:
                prefix = DEFAULT_PREFIXES

            ubot_prefixes[client.me.id] = prefix
            return client

        except asyncio.TimeoutError:
            logger.error(f"⏳ Timeout: Userbot {ubot_id} terlalu lama merespon. Skipped.")
            try:
                if client.is_connected:
                    await client.stop()
            except Exception:
                pass
            return None

        except Exception as e:
            error_str = str(e).upper()
            common_errors = ["SESSION_REVOKED", "USER_DEACTIVATED", "AUTH_KEY_UNREGISTERED", "AUTH_KEY_DUPLICATED"]
            logger.error(f"Gagal memulai userbot {ubot_id}: {e}")
            if any(err in error_str for err in common_errors):
                await ctx.db.remove_ubot(ubot_id)
                logger.warning(f"Data userbot {ubot_id} dihapus.")
            return None

    async def start_all_ubots(self):
        userbots = await ctx.db.get_userbots()
        total_ubots = len(userbots)

        if not userbots:
            logger.info("ℹ️ Tidak ada userbot di database.")
            return 0

        logger.info(f"🚀 Memulai {total_ubots} userbot dengan metode Batching...")
        logger.info(f"⚙️ Config: {self.BATCH_SIZE} bot / {self.BATCH_DELAY} detik")

        success_count = 0

        for i in range(0, total_ubots, self.BATCH_SIZE):
            batch = userbots[i : i + self.BATCH_SIZE]
            batch_num = (i // self.BATCH_SIZE) + 1

            logger.info(f"🔄 Memproses Batch {batch_num} ({len(batch)} bot)...")

            tasks = [self.start_ubot(ubot) for ubot in batch]
            results = await asyncio.gather(*tasks)

            success_in_batch = sum(1 for r in results if r is not None)
            success_count += success_in_batch

            if i + self.BATCH_SIZE < total_ubots:
                await asyncio.sleep(self.BATCH_DELAY)

        logger.info(f"=== STARTUP SELESAI ===")
        logger.info(f"✅ Total Sukses: {success_count}/{total_ubots}")

        return success_count
