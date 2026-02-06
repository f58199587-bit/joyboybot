from aiorun import run

from src.config import (
    API_HASH,
    API_ID,
    BOT_NAME,
    BOT_TOKEN,
    ENCRYPTION_KEY_HOLDER,
    OWNER_ID,
    ctx,
)
from src.core.clients import BaseClient
from src.database import DatabaseClient, State
from src.helpers import (
    ButtonUtils,
    ChatCacheManager,
    FileCleanupManager,
    FontManager,
    HandlerRegistry,
    KeyManager,
    LanguageLoader,
    MediaDownloader,
    ReadUser,
    SpotifyAPI,
    StreamingTools,
    TaskManager,
    installPeer,
    shutdown_callback,
)
from src.logs import logger

from .web_server import start_web_async

LanguageLoader.load_languages("src/lang")
ButtonUtils.initialize()


async def start_userbots():
    from src.core.startup import UbotManager

    ubot_manager = UbotManager()
    ctx.ubot_manager = ubot_manager
    success_count = await ubot_manager.start_all_ubots()
    message = "🔥**Bot berhasil diaktifkan**🔥\n" f"✅ **Total User: {success_count}**"
    await ctx.db.set_var(ctx.bot.me.id, "total_users", success_count)
    try:
        await ctx.bot.send_message(OWNER_ID, f"<blockquote>{message}</blockquote>")
    except Exception:
        pass


async def start_main_bot():

    logger.info("🤖 Starting main bot...")
    bot = BaseClient(
        name="Bot",
        api_id=API_ID,
        api_hash=API_HASH,
        bot_token=BOT_TOKEN,
        device_model=BOT_NAME,
        plugins={"root": "src.assistant"},
    )
    await bot.start()
    HandlerRegistry.attach_handlers(bot)
    await bot.add_reseller()
    await bot.setup_bot()
    ctx.bot = bot
    logger.info("✅ Main bot started successfully.")


async def start_task():
    await ctx.task_manager.create_task(installPeer(), name="installPeer")
    await ctx.task_manager.create_task(ReadUser(), name="ReadUser")
    await ctx.task_manager.create_task(ctx.file_cleanup.start_cleanup_scheduler(interval_hours=6), name="file_cleanup")
    ctx.schedule.start()


async def main():
    setup_fonts = FontManager()
    setup_fonts._ensure_font_repo()
    ctx.stream_manager = StreamingTools()
    ctx.spotify_manager = SpotifyAPI()
    ctx.task_manager = TaskManager()
    ctx.file_cleanup = FileCleanupManager(download_path="downloads", max_age_hours=24)
    ctx.cache_chats = ChatCacheManager
    ctx.downloader_manager = MediaDownloader(cookies_file_path="src/assets/youtube.txt")
    try:
        key_manager = KeyManager()
        secret_key, _ = key_manager.handle_arguments()
        ENCRYPTION_KEY_HOLDER[0] = secret_key
        ctx.db = DatabaseClient()
        ctx.state = State()
        await ctx.db.initialize()
        await start_main_bot()
        await start_userbots()
        await start_task()
        if ctx.bot.me.id == 8041331097:
            await ctx.task_manager.create_task(start_web_async(), name="WebServer")

    except KeyboardInterrupt:
        logger.warning("Forced stop… Bye!")


if __name__ == "__main__":
    run(
        main(),
        use_uvloop=True,
        shutdown_callback=shutdown_callback,
    )
