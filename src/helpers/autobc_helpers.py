import asyncio
import os
import random
import traceback
from datetime import datetime

from pyrogram.errors import FloodPremiumWait, FloodWait, UserBannedInChannel

from src.config import AUTOBC_STATUS, BLACKLIST_GCAST, ctx
from src.logs import logger


class AutoBroadcastHandler:
    def __init__(self):
        super().__init__()

    async def get_messages(self, client):
        try:
            entries = await ctx.db.get_var(client.me.id, "AUTO_GCAST") or []
            messages = []
            for e in entries:
                try:
                    msg = await client.get_messages("me", int(e["message_id"]))
                    messages.append(msg)
                except Exception as e:
                    logger.warning(f"Failed to get message {e['message_id']}: {e}")
            return messages
        except Exception as e:
            logger.error(f"Failed to get messages for {client.me.id}: {e}")
            return []

    async def safe_send_message(self, selected_msg, chat_id, watermark=None):
        client = selected_msg._client
        db_key = f"topic_{client.me.id}_{chat_id}"
        data_thread_id = await ctx.db.get_var(client.me.id, db_key)
        thread_id = int(data_thread_id["topic_id"]) if data_thread_id else None
        user_id = client.me.id

        try:
            text = selected_msg.text
            caption = selected_msg.caption
            final_caption = None
            entities = selected_msg.entities
            entities_caption = selected_msg.caption_entities

            if watermark:
                if text:
                    final_caption = f"{text}\n\n{watermark}"
                elif caption:
                    final_caption = f"{caption}\n\n{watermark}"
                else:
                    final_caption = watermark
            else:
                final_caption = text if text else caption

            if selected_msg.text and not (
                selected_msg.photo
                or selected_msg.video
                or selected_msg.animation
                or selected_msg.audio
                or selected_msg.document
                or selected_msg.sticker
            ):
                await client.send_message(
                    chat_id,
                    final_caption or selected_msg.text,
                    message_thread_id=thread_id,
                    entities=entities,
                )
                await asyncio.sleep(3)
                return {"status": "success"}

            cache_dir = f".cache/cache_autobc/{user_id}/{selected_msg.id}/"
            os.makedirs(cache_dir, exist_ok=True)
            cached_file = None
            for file in os.listdir(cache_dir):
                cached_file = os.path.join(cache_dir, file)
                break
            if not cached_file:
                # logger.info(f"[{user_id}] Downloading and caching media {selected_msg.id}...")
                cached_file = await selected_msg.download(file_name=cache_dir)
            # else:
            # logger.info(f"[{user_id}] Using cached media {selected_msg.id}")
            if selected_msg.photo:
                await client.send_photo(
                    chat_id,
                    cached_file,
                    caption=final_caption,
                    message_thread_id=thread_id,
                    caption_entities=entities_caption,
                )
                # logger.info(f"[{user_id}] send photo to chat: {chat_id}")
            elif selected_msg.video:
                await client.send_video(
                    chat_id,
                    cached_file,
                    caption=final_caption,
                    message_thread_id=thread_id,
                    caption_entities=entities_caption,
                )
                # logger.info(f"[{user_id}] send video to chat: {chat_id}")
            elif selected_msg.animation:
                await client.send_animation(
                    chat_id,
                    cached_file,
                    caption=final_caption,
                    message_thread_id=thread_id,
                    caption_entities=entities_caption,
                )
                # logger.info(f"[{user_id}] send animation to chat: {chat_id}")
            elif selected_msg.audio:
                await client.send_audio(
                    chat_id,
                    cached_file,
                    caption=final_caption,
                    message_thread_id=thread_id,
                    caption_entities=entities_caption,
                )
                # logger.info(f"[{user_id}] send audio to chat: {chat_id}")
            elif selected_msg.document:
                await client.send_document(
                    chat_id,
                    cached_file,
                    caption=final_caption,
                    message_thread_id=thread_id,
                    caption_entities=entities_caption,
                )
                # logger.info(f"[{user_id}] send document to chat: {chat_id}")
            elif selected_msg.sticker:
                await client.send_sticker(chat_id, cached_file, message_thread_id=thread_id)
                # logger.info(f"[{user_id}] send sticker to chat: {chat_id}")
            else:
                logger.warning(f"[{user_id}] Unknown media type for autobc message.")
                return {"status": "failed", "error": "UnknownMediaType"}

            await asyncio.sleep(3)
            return {"status": "success"}

        except (FloodWait, FloodPremiumWait) as e:
            logger.warning(f"FloodWait AutoBC {client.me.id} {e.value}s on chat {chat_id}")
            await asyncio.sleep(e.value)
            return await self.safe_send_message(selected_msg, chat_id, watermark)

        except UserBannedInChannel as e:
            return {"status": "banned", "error": str(e)}

        except Exception as e:
            # logger.error(f"[{user_id}] Error sending message: {type(e).__name__} - {e}")
            return {"status": "failed", "error": f"{type(e).__name__}: {str(e)}"}

    async def safe_send_message_backup(self, selected_msg, chat_id, watermark=None):
        thread_id = await ctx.db.get_var(chat_id, "SELECTED_TOPIC") or None
        try:
            client = selected_msg._client

            if watermark:
                logger.info(f"Found watermark autobc message {client.me.id}")
                text = selected_msg.text
                caption = selected_msg.caption

                if text:
                    logger.info(f"Text autobc message {client.me.id}")
                    await client.send_message(chat_id, f"{text}\n\n{watermark}", message_thread_id=thread_id)
                elif caption:
                    logger.info(f"Media autobc message {client.me.id}")
                    media_types = [
                        ("photo", selected_msg.photo),
                        ("video", selected_msg.video),
                        ("animation", selected_msg.animation),
                        ("audio", selected_msg.audio),
                        ("document", selected_msg.document),
                        ("sticker", selected_msg.sticker),
                    ]

                    file_id = None
                    for media_type, media_obj in media_types:
                        if media_obj:
                            file_id = media_obj.file_id
                            break

                    if file_id:
                        await client.send_cached_media(
                            chat_id,
                            file_id,
                            caption=f"{caption}\n\n{watermark}",
                            message_thread_id=thread_id,
                        )
                else:
                    # Handle media tanpa caption
                    media_types = [
                        ("photo", selected_msg.photo),
                        ("video", selected_msg.video),
                        ("animation", selected_msg.animation),
                        ("audio", selected_msg.audio),
                        ("document", selected_msg.document),
                        ("sticker", selected_msg.sticker),
                    ]

                    file_id = None
                    for media_type, media_obj in media_types:
                        if media_obj:
                            file_id = media_obj.file_id
                            break

                    if file_id:
                        await client.send_cached_media(
                            chat_id,
                            file_id,
                            caption=watermark,
                            message_thread_id=thread_id,
                        )
            else:
                logger.info(f"copy autobc message {client.me.id}")
                await selected_msg.copy(chat_id, message_thread_id=thread_id)

            await asyncio.sleep(3)
            return {"status": "success"}

        except (FloodWait, FloodPremiumWait) as e:
            await asyncio.sleep(e.value)
            return await self.safe_send_message(selected_msg, chat_id, watermark)
        except UserBannedInChannel as e:
            return {"status": "banned", "error": str(e)}
        except Exception as e:
            return {"status": "failed", "error": f"{type(e).__name__}: {str(e)}"}

    async def sending_message(self, client):
        try:
            messages = await self.get_messages(client)
        except OSError:
            logger.error(f"Koneksi {client.me.id} putus")
            if client.me.id in AUTOBC_STATUS:
                AUTOBC_STATUS.remove(client.me.id)
            return
        if not messages:
            return
        while client.me.id in AUTOBC_STATUS:
            try:
                logger.info(f"AutoBC started for user {client.me.id} ({client.me.first_name})")

                plan = await ctx.db.get_var(client.me.id, "plan")
                watermark = None
                if plan != "is_pro":
                    watermark = f"<blockquote><b>{client.robot}AutoBC by @{ctx.bot.username}</b></blockquote>"
                if not await ctx.db.get_var(client.me.id, "DELAY_GCAST"):
                    delay = 300
                else:
                    delay = int(await ctx.db.get_var(client.me.id, "DELAY_GCAST"))
                done = await ctx.db.get_var(client.me.id, "ROUNDS") or 0
                group, failed = 0, 0
                blacklist = set(await ctx.db.get_list_from_var(client.me.id, "BLACKLIST_GCAST") or []) | set(
                    BLACKLIST_GCAST
                )

                error_details = {}
                banned_count = 0

                selected_msg = random.choice(messages)
                chats = await client.get_chat_id("group")
                logger.info(f"Processing {len(chats)} chats with delay {delay}s")
                for chat_id in chats:
                    if client.me.id not in AUTOBC_STATUS:
                        break
                    if chat_id in blacklist:
                        continue
                    result = await self.safe_send_message(selected_msg, chat_id, watermark)

                    if isinstance(result, dict):
                        if result["status"] == "success":
                            group += 1
                        elif result["status"] == "banned":
                            failed += 1
                            banned_count += 1
                            error_type = "UserBannedInChannel"
                            error_details[error_type] = error_details.get(error_type, 0) + 1

                            await ctx.db.remove_var(client.me.id, "AUTOBC")
                            if client.me.id in AUTOBC_STATUS:
                                AUTOBC_STATUS.remove(client.me.id)
                            await client.send_message(
                                "me",
                                f"**{client.warn}Your account has limited access**\n"
                                f"AutoBC has been disabled.\n"
                                f"Reason: {result.get('error', 'UserBannedInChannel')}",
                            )
                            break
                        elif result["status"] == "failed":
                            failed += 1

                            error_msg = result.get("error", "Unknown error")
                            error_type = error_msg.split(":")[0] if ":" in error_msg else error_msg
                            error_details[error_type] = error_details.get(error_type, 0) + 1

                done += 1
                now_ts = datetime.utcnow().timestamp()
                await asyncio.gather(
                    ctx.db.set_var(client.me.id, "ROUNDS", done),
                    ctx.db.set_var(client.me.id, "SUCCES_GROUP", group),
                    ctx.db.set_var(client.me.id, "LAST_TIME", now_ts),
                )

                summary = (
                    f"<b><i>{client.warn}Autobc Done\n"
                    f"{client.sukses}Berhasil : {group} Chat\n"
                    f"{client.gagal}Gagal : {failed} Chat\n"
                )

                if error_details:
                    summary += f"\n{client.gagal}<b>Detail Error:</b>\n"
                    for error_type, count in error_details.items():
                        summary += f"  • {error_type}: {count}x\n"

                summary += f"{client.msg}Putaran Ke {done} Delay {delay} detik</i></b>"

                try:
                    await client.send_message("me", summary)
                except Exception:
                    await ctx.db.remove_var(client.me.id, "AUTOBC")
                    if client.me.id in AUTOBC_STATUS:
                        AUTOBC_STATUS.remove(client.me.id)
                await asyncio.sleep(delay)
            except Exception:
                logger.error(traceback.format_exc())

    async def start_autobc(self):
        active_users = ctx.session.get_list()
        for user_id in active_users:
            client = ctx.session.get_session(user_id)
            if not client:
                continue

            is_active = await ctx.db.get_var(user_id, "AUTOBC")
            if not is_active:
                continue

            if user_id in AUTOBC_STATUS:
                continue

            last_time = await ctx.db.get_var(user_id, "LAST_TIME") or 0
            delay = int(await ctx.db.get_var(user_id, "DELAY_GCAST") or 300)

            if (datetime.utcnow().timestamp() - last_time) < delay:
                continue

            AUTOBC_STATUS.append(user_id)
            await ctx.task_manager.create_task(self.sending_message(client), name=f"autobc_{user_id}")
            await asyncio.sleep(5)


@ctx.schedule.cron("*/30 * * * *")
async def _():
    autobroadcast = AutoBroadcastHandler()
    await autobroadcast.start_autobc()
