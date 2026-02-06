import asyncio
import ctypes
import gc
import os
import platform
import subprocess
import sys
import time
import traceback
import zipfile
from datetime import datetime

from pyrogram.helpers import kb

from src.config import (
    BOT_ID,
    BOT_NAME,
    DB_NAME,
    IS_JASA_PRIVATE,
    LOG_BACKUP,
    LOG_SELLER,
    OWNER_ID,
    WaktuJakarta,
    ctx,
)
from src.logs import logger

from .message_helpers import MessageHelpers
from .tools_helpers import Tools


async def installing_user(client):
    async with asyncio.Semaphore(20):
        try:
            await ctx.cache_chats.preload_user_data(client)
            return True
        except Exception as e:
            logger.error(f"Error installing user {client.me.id}: {str(e)}")
            return False


async def installPeer():
    try:
        user_list = ctx.session.get_list()
        total_users = len(user_list)
        logger.info(f"🚀 Starting InstallPeer for {total_users} users...")

        start_time = time.time()

        tasks = []
        for user_id in user_list:
            client = ctx.session.get_session(user_id)
            if client:
                task = await ctx.task_manager.create_task(installing_user(client), name=f"InstallPeer_{client.me.id}")
                tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        success_count = sum(1 for result in results if result is True)
        load_time = time.time() - start_time

        cache_stats = ctx.cache_chats.get_cache_stats()

        message = (
            "🚀 **Startup Cache Preload Complete**\n\n"
            f"✅ **Success:** {success_count}/{total_users} users\n"
            f"⏱️ **Load Time:** {load_time:.2f}s\n"
            f"📊 **Cache Stats:**\n"
            f"   • Cached Users: {cache_stats['cached_users']}\n"
            f"   • Total Chats: {cache_stats['total_chats_cached']}\n"
            f"   • Memory Usage: {cache_stats['cache_size']}"
        )

        return await ctx.bot.send_message(OWNER_ID, message)

    except Exception as e:
        error_msg = f"❌ **Error in installPeer:**\n`{str(e)}`"
        return await ctx.bot.send_message(OWNER_ID, error_msg)


async def sending_user(user_id):
    try:

        def langs(key):
            return ctx.bot.get_strings(key, "gaul")

        return await ctx.bot.send_message(
            user_id,
            f"<blockquote><b>Akun anda tidak dapat memberikan Respon!!\n\nHarap Hentikan Sesi Perangkat dengan nama <code>{BOT_NAME}</code>. Lalu, lakukan Re-Deploy atau klik Lanjut Pembuatan Ulang Userbot di bawah (JIKA MERASA ANDA MASIH MEMILIKI SISA WAKTU EXPIRED USERBOT).</b></blockquote>",
            reply_markup=kb(
                [[langs("lanjut_buat_userbot")]],
                resize_keyboard=True,
                one_time_keyboard=True,
            ),
        )
    except Exception:
        return


async def stoped_ubot(userid):

    client = ctx.session.get_session(userid)
    if client:
        await ctx.db.remove_ubot(client.me.id)
        await ctx.db.rem_expired_date(client.me.id)
        await ctx.db.remove_var(client.me.id, "plan")
        await ctx.db.revoke_token(client.me.id, deleted=True)
        try:
            return await client.log_out()
        except Exception:
            pass


async def shutdown_callback(loop=None):
    logger.info("🛑 Shutdown sequence initiated...")

    try:
        ctx.schedule.stop()

        await ctx.task_manager.cancel_all()

        logger.info("🧹 Cleaning up resources...")

        try:
            if hasattr(ctx, "stream_manager"):
                ctx.stream_manager.queue.clear_all()
                ctx.stream_manager.active_calls.clear_all()
        except Exception:
            pass

        try:
            await asyncio.wait_for(ctx.file_cleanup.cleanup_old_files(), timeout=2.0)
        except Exception:
            pass

        logger.info("💾 Closing database connection...")
        try:
            await asyncio.wait_for(Tools.close_fetch(), timeout=2.0)
            await asyncio.wait_for(ctx.db.close(), timeout=2.0)
        except Exception as e:
            logger.warning(f"⚠️ Database close warning: {e}")

        current_task = asyncio.current_task()
        all_tasks = [t for t in asyncio.all_tasks() if t is not current_task and not t.done()]

        if all_tasks:
            logger.info(f"🧹 Cancelling {len(all_tasks)} remaining asyncio tasks...")
            for task in all_tasks:
                try:
                    task.cancel()
                except Exception:
                    pass
        gc.collect()
        if platform.system() == "Linux":
            try:
                ctypes.CDLL("libc.so.6").malloc_trim(0)
            except Exception:
                pass

        logger.info("👋 Shutdown sequence complete.")

    except Exception as e:
        logger.error(f"❌ Error in shutdown callback: {e}")
        logger.error(traceback.format_exc())


def is_systemd_service():
    try:
        current_dir = os.path.basename(os.getcwd())

        result = subprocess.run(["systemctl", "is-active", current_dir], capture_output=True, text=True, timeout=2)

        return result.stdout.strip() == "active"

    except Exception:
        return False


async def restart_process():
    try:
        logger.info("🔄 Initiating restart...")

        try:
            await asyncio.wait_for(shutdown_callback(), timeout=15.0)
        except asyncio.TimeoutError:
            logger.warning("⚠️ Shutdown callback timed out! Forcing restart immediately...")
        except Exception as e:
            logger.error(f"⚠️ Error during shutdown: {e}")
        logger.info("🚀 Executing restart...")

        if is_systemd_service():
            logger.info("🚀 Systemd service detected, exiting for auto-restart...")
            os._exit(0)
        else:
            logger.info("🚀 Manual mode detected, restarting via execl...")
            os.execl(sys.executable, sys.executable, "-m", "src", *sys.argv[1:])

    except Exception as e:
        logger.error(f"❌ Gagal restart: {e}")
        os._exit(1)


async def handle_user_expired(user_id: int, msg=None):
    client = ctx.session.get_session(user_id)
    if client:
        try:
            await client.unblock_user(ctx.bot.me.username)
            if msg:
                await ctx.bot.send_message(client.me.id, msg)
        except Exception:
            pass
        try:
            await client.log_out()
        except Exception:
            pass
        ctx.session.remove_session(user_id)
    await ctx.db.remove_ubot(user_id)
    await ctx.db.remove_var(user_id, "plan")
    await ctx.db.rem_expired_date(user_id)
    await ctx.db.revoke_token(user_id, deleted=True)
    return await ctx.bot.send_message(LOG_SELLER, f"✅ Userbot {user_id} cleaned up successfully.")


async def handle_user_frozen(user_id: int):
    try:
        users = await ctx.bot.get_users(user_id)
    except Exception:
        return
    try:
        if getattr(users, "is_frozen") or getattr(users, "is_deleted"):
            ctx.session.remove_session(user_id)
            await ctx.db.remove_ubot(user_id)
            await ctx.db.remove_var(user_id, "plan")
            await ctx.db.rem_expired_date(user_id)
            await ctx.db.revoke_token(user_id, deleted=True)
            return await ctx.bot.send_message(
                LOG_SELLER,
                f"✅ Deleted userbot {user_id} because is frozen or deleted account.",
            )
    except Exception:
        logger.error(traceback.format_exc())


@ctx.schedule.cron("0 * * * *")
async def ExpiredUser():
    user_ids = ctx.session.get_list()
    logger.info(f"📊 Checking {len(user_ids)} users for expiry...")

    expired_count = 0
    frozen_count = 0

    for user_id in user_ids:
        try:
            now = datetime.now(WaktuJakarta)
            exp = await ctx.db.get_expired_date(user_id)
            if not exp:
                continue

            if now >= exp:
                msg = MessageHelpers.expired_message(user_id)
                await ctx.bot.send_message(LOG_SELLER, msg)
                await handle_user_expired(user_id, msg)
                expired_count += 1
            else:
                if await handle_user_frozen(user_id):
                    frozen_count += 1

        except TypeError:
            logger.error(f"Expired error {user_id}: {traceback.format_exc()}")

            return await ctx.bot.send_message(LOG_SELLER, f"Expired error {user_id}\n\n{traceback.format_exc()}")
        except Exception as e:
            logger.error(f"Expired error {user_id}: {e}")
            return await ctx.bot.send_message(LOG_SELLER, f"Expired error {user_id} as {e}")

    if expired_count > 0 or frozen_count > 0:
        logger.info(f"🔍 Expired: {expired_count}, Frozen: {frozen_count}")


@ctx.schedule.cron("0 * * * *")
async def ValidyUser():
    user_ids = ctx.session.get_list()
    logger.info(f"📊 Checking {len(user_ids)} users for validation...")

    log_out = 0

    for user_id in user_ids:
        try:
            userbot = ctx.session.get_session(user_id)
            if not userbot:
                await ctx.bot.send_message(LOG_SELLER, f"**Userbot `{user_id}` not found in ctx.session.**")
                await handle_user_expired(user_id)
                log_out += 1
        except Exception as e:
            logger.error(f"Deleted error {user_id}: {e}")

    if log_out > 0:
        logger.info(f"🔍 Not active: {log_out} ")


@ctx.schedule.cron("0 0 * * *")
async def CheckUsers():
    try:
        now = datetime.now(WaktuJakarta)
        timestamp = now.strftime("%Y-%m-%d_%H-%M")
        temp_db_name = f"backup_temp_{timestamp}.db"
        zip_filename = f"{BOT_NAME}_{timestamp}.zip"
        await ctx.db.export_backup(temp_db_name)
        with zipfile.ZipFile(zip_filename, "w", zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(temp_db_name, DB_NAME)

            if os.path.exists(".env"):
                zipf.write(".env", ".env")

        caption = (
            f"📦 **Backup Database {BOT_NAME}**\n"
            f"📅 Tanggal: {now.strftime('%d %B %Y')}\n"
            f"🕒 Jam: {now.strftime('%H:%M')}\n"
            f"🛡️ Mode: **Safe Backup (WAL Merged)**"
        )
        await ctx.bot.send_document(LOG_BACKUP, zip_filename, caption=caption)
    except Exception as e:
        await ctx.bot.send_message(LOG_BACKUP, f"❌ **Gagal Backup:**\n`{e}`")

    finally:
        if os.path.exists(temp_db_name):
            os.remove(temp_db_name)
        if os.path.exists(zip_filename):
            os.remove(zip_filename)


@ctx.schedule.cron("0 * * * *")
async def ExpiredSewa():
    if not IS_JASA_PRIVATE:
        return
    try:
        now = datetime.now(WaktuJakarta)
        exp = await ctx.db.get_expired_date(BOT_ID)

        if not exp:
            return

        if now >= exp:
            await ctx.bot.send_message(
                OWNER_ID,
                "<blockquote><b>Maaf, masa aktif Bot Sewa Private Anda sudah habis!!\nSilahkan kontak @navycode or @kenapasinan untuk memperpanjang masa aktif ctx.bot.</b></blockquote>",
            )
            await ctx.db.rem_expired_date(BOT_ID)
            logger.info("🔔 Bot sewa private expired")

    except Exception as e:
        logger.error(f"ERROR EXPIRED SEWA: {e}")


@ctx.schedule.cron("*/10 * * * *")
async def memory_cleanup():
    n = gc.collect()

    if platform.system() == "Linux":
        try:
            ctypes.CDLL("libc.so.6").malloc_trim(0)
        except Exception:
            pass

    logger.info(f"🧹 Memory Cleanup: {n} objects collected.")
