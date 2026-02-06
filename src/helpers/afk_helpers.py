import asyncio
import os
import time
import traceback

from pyrogram import enums, errors

from src.config import ctx
from src.logs import logger

from .buttons_helpers import ButtonUtils
from .media_helpers import VideoFX
from .tools_helpers import Tools

videofx_helper = VideoFX()


class AFK_:
    @staticmethod
    async def set_afk(client, message, langs):

        proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
        try:
            rep = message.reply_to_message
            if not rep and len(message.command) > 1:
                if len(message.command) < 3:
                    return await proses.edit(
                        f"{client.gagal}**Usage: `{message.text.split()[0]} mode` (private/all) . **Or `{message.text.split()[0]} anim` (on/off)**",
                    )
                if message.command[1] not in ["mode", "anim"]:
                    return await proses.edit(
                        f"{client.gagal}**Usage: `{message.text.split()[0]} mode` (private/all)** . **Or `{message.text.split()[0]} anim` (on/off)**",
                    )
                if message.command[2] not in ["private", "all", "on", "off"]:
                    return await proses.edit(
                        f"{client.gagal}**Usage: `{message.text.split()[0]} mode` (private/all)** . **Or `{message.text.split()[0]} anim` (on/off)**",
                    )
                _, mode, type = message.command[:3]
                if type == "private":
                    await ctx.db.set_var(client.me.id, "mode", type)
                    return await proses.edit(f"{client.sukses}**AFk {mode} set to: `{type}`.**")
                elif type == "all":
                    await ctx.db.remove_var(client.me.id, mode)
                    return await proses.edit(f"{client.sukses}**AFk {mode} set to: `{type}`.**")
                elif type == "off":
                    await ctx.db.remove_var(client.me.id, mode)
                    return await proses.edit(f"{client.sukses}**AFk {mode} set to: `{type}`.**")
                elif type == "on":
                    await ctx.db.set_var(client.me.id, mode, True)
                    return await proses.edit(f"{client.sukses}**AFk {mode} set to: `{type}`.**")

                else:
                    return await proses.edit(langs("need_reply").format(client.gagal))
            if not rep:
                return await proses.edit(langs("need_reply").format(client.gagal))

            afk_anim = await ctx.db.get_var(client.me.id, "anim")
            if afk_anim and not rep.media:
                try:
                    text = rep.text or rep.caption or ""
                    parsed_text, buttons = ButtonUtils.parse_msg_buttons(text)
                    if parsed_text and not buttons:
                        await AFK_.pre_generate_afk_animation(client, parsed_text, message)
                except Exception as e:
                    logger.warning(f"[{client.me.id}] Failed to pre-generate AFK animation: {e}")
            if rep.media and rep.media != enums.MessageMediaType.WEB_PAGE_PREVIEW:
                copy = await Tools.copy_or_download(client, message)
                sent = await client.send_message(ctx.bot.me.username, "/id afk", reply_to_message_id=copy.id)
                await asyncio.sleep(1)
                await sent.delete()
                await copy.delete()
                type = ctx.state.get(client.me.id, "afk")
                value = {
                    "type": type["type"],
                    "file_id": type["file_id"],
                    "result": rep.caption,
                }
            else:
                value = {"type": "text", "file_id": "", "result": rep.text}
            await ctx.db.set_var(client.me.id, "AFK", value)
            return await proses.edit(
                f"{client.sukses}**AFK status set to: [this]({rep.link})",
                disable_web_page_preview=True,
            )
        except Exception as er:
            logger.error(traceback.format_exc())
            return await proses.edit(langs("error").format(client.gagal, str(er)))

    @staticmethod
    async def pre_generate_afk_animation(client, text, message):
        try:

            cache_dir = f".cache/cache_afk/{client.me.id}/"

            teks = await Tools.escape_filter(message, text, Tools.parse_words, target_chat_id=None)

            import hashlib

            text_hash = hashlib.md5(teks.encode()).hexdigest()[:8]
            unique_id = f"{client.me.id}_{text_hash}"

            os.makedirs(cache_dir, exist_ok=True)

            cached_file = os.path.join(cache_dir, f"{unique_id}.webm")

            if os.path.exists(cached_file):
                logger.info(f"[{client.me.id}] AFK animation already exists: {text_hash}")
                return

            logger.info(f"[{client.me.id}] Pre-generating AFK animation: {text_hash}")

            output_path = os.path.join(cache_dir, f"{unique_id}.mp4")
            await videofx_helper.text_to_video(teks, output_path)
            await videofx_helper.video_to_sticker(output_path, cached_file)

            if os.path.exists(output_path):
                os.remove(output_path)

            logger.info(f"[{client.me.id}] AFK animation pre-generated: {cached_file}")

        except Exception as e:
            logger.error(f"[{client.me.id}] Error pre-generating AFK animation: {e}")
        return

    @staticmethod
    async def send_afk_buttons(client, message, button):
        time.time()
        chat_id = message.from_user.id if message.from_user else message.chat.id
        last_msg_id = await ctx.db.get_var(chat_id, "afk_last_message")
        if last_msg_id:
            try:
                await client.delete_messages(message.chat.id, last_msg_id)
                await ctx.db.remove_var(message.chat.id, "afk_last_message")
            except Exception:
                pass

        ctx.state.set(client.me.id, "afk", id(message))
        only_private = await ctx.db.get_var(client.me.id, "mode")
        if only_private:
            if message.chat.type != enums.ChatType.PRIVATE:
                return

        if button:
            try:
                await ButtonUtils.send_inline_bot_result(
                    message,
                    message.chat.id,
                    ctx.bot.me.username,
                    "inline_afk",
                    reply_to_message_id=message.id,
                )
                chat_id = ctx.state.get("inline_afk", "inline_afk").get("chat")
                message_id = ctx.state.get("inline_afk", "inline_afk").get("_id")
                await ctx.db.set_var(chat_id, "afk_last_message", message_id)
                return
            except errors.SlowmodeWait as e:
                await asyncio.sleep(e.value)
                await ButtonUtils.send_inline_bot_result(
                    message,
                    message.chat.id,
                    ctx.bot.me.username,
                    "inline_afk",
                    reply_to_message_id=message.id,
                )
                chat_id = ctx.state.get("inline_afk", "inline_afk").get("chat")
                message_id = ctx.state.get("inline_afk", "inline_afk").get("_id")
                await ctx.db.set_var(chat_id, "afk_last_message", message_id)
                return
            except Exception:
                raise

    @staticmethod
    async def send_afk_no_buttons(client, message, one, type, file_id):
        teks = await Tools.escape_filter(message, one, Tools.parse_words, target_chat_id=None)
        if type == "text":
            try:
                sent = await message.edit_or_reply(
                    teks,
                    parse_mode=enums.ParseMode.HTML,
                    reply_to_message_id=message.id,
                )
            except errors.ChatWriteForbidden:
                return
        else:
            senders = {
                "photo": message.reply_photo,
                "voice": message.reply_voice,
                "audio": message.reply_audio,
                "video": message.reply_video,
                "animation": message.reply_animation,
                "document": message.reply_document,
                "sticker": message.reply_sticker,
                "video_note": message.reply_video_note,
            }

            try:
                didel = await getattr(ctx.bot, f"send_{type}")(client.me.id, file_id)
                async for m in client.search_messages(ctx.bot.username, limit=1):
                    media_obj = getattr(m, type, None)
                    new_fileid = getattr(media_obj, "file_id", None) if media_obj else None
                    break
                else:
                    return await message.edit_or_reply("**AFK: File not found.**")

                kwargs = {"reply_to_message_id": message.id}
                if type not in ["sticker", "video_note"]:
                    kwargs["caption"] = teks
                    kwargs["parse_mode"] = enums.ParseMode.HTML
                try:
                    sent = await senders[type](new_fileid, **kwargs)
                except Exception:
                    sent = await message.edit_or_reply(
                        teks,
                        parse_mode=enums.ParseMode.HTML,
                        reply_to_message_id=message.id,
                    )
                except errors.ChatWriteForbidden:
                    return
                await ctx.bot.delete_messages(ctx.bot.username, didel.id)

            except Exception:
                return await message.edit_or_reply(f"**AFK send error:** `{traceback.format_exc()}`")
        return await ctx.db.set_var(message.chat.id, "afk_last_message", sent.id)

    @staticmethod
    async def send_afk_animation(client, message, one):

        cache_dir = f".cache/cache_afk/{client.me.id}/"

        teks = await Tools.escape_filter(message, one, Tools.parse_words, target_chat_id=None)

        import hashlib

        text_hash = hashlib.md5(teks.encode()).hexdigest()[:8]
        unique_id = f"{client.me.id}_{text_hash}"

        os.makedirs(cache_dir, exist_ok=True)

        cached_file = None
        for file in os.listdir(cache_dir):
            if file.startswith(unique_id) and file.endswith(".webm"):
                cached_file = os.path.join(cache_dir, file)
                break

        if not cached_file:
            logger.info(f"[{client.me.id}] Creating new AFK animation with unique ID: {text_hash}")

            output_path = os.path.join(cache_dir, f"{unique_id}.mp4")
            cached_file = os.path.join(cache_dir, f"{unique_id}.webm")

            await videofx_helper.text_to_video(teks, output_path)
            await videofx_helper.video_to_sticker(output_path, cached_file)

            if os.path.exists(output_path):
                os.remove(output_path)

            logger.info(f"[{client.me.id}] New AFK animation cached: {cached_file}")
        else:
            logger.info(f"[{client.me.id}] Using cached AFK animation: {text_hash}")

        try:
            sent = await message.reply_sticker(cached_file)
            return await ctx.db.set_var(message.chat.id, "afk_last_message", sent.id)
        except Exception:
            logger.error(f"[{client.me.id}] Error sending AFK animation: {message.chat.id}")
            return

    @staticmethod
    async def get_afk(client, message, langs):

        try:
            data = await ctx.db.get_var(client.me.id, "AFK")
            if not data:
                return
            afk_anim = await ctx.db.get_var(client.me.id, "anim")
            time.time()
            chat_id = message.from_user.id if message.from_user else message.chat.id

            type = data["type"]
            file_id = data["file_id"]
            one, button = ButtonUtils.parse_msg_buttons(data["result"])
            last_msg_id = await ctx.db.get_var(chat_id, "afk_last_message")
            if last_msg_id:
                try:
                    await client.delete_messages(message.chat.id, last_msg_id)
                    await ctx.db.remove_var(message.chat.id, "afk_last_message")
                except Exception:
                    pass

            ctx.state.set(client.me.id, "afk", id(message))
            only_private = await ctx.db.get_var(client.me.id, "mode")
            if only_private:
                if message.chat.type != enums.ChatType.PRIVATE:
                    return

            if button:
                return await AFK_.send_afk_buttons(client, message, button)
            if afk_anim and type == "text":
                return await AFK_.send_afk_animation(client, message, one)
            else:
                return await AFK_.send_afk_no_buttons(client, message, one, type, file_id)

        except Exception:
            raise

    @staticmethod
    async def unset_afk(client, message, langs):

        vars = await ctx.db.get_var(client.me.id, "AFK")
        if not vars:
            return
        if not message.from_user:
            return
        text = message.text or message.caption or ""
        if "afk" in text:
            return
        afk_text = f"<b>{client.sukses}Back to Online!!</b>"
        last_message = await ctx.db.get_var(message.chat.id, "afk_last_message")
        if last_message:
            try:
                await client.delete_messages(message.chat.id, last_message)
                await ctx.db.remove_var(message.chat.id, "afk_last_message")
            except Exception:
                pass
        await ctx.db.remove_var(client.me.id, "AFK")
        await message.reply(afk_text)
        async for m in client.get_chat_history(message.chat.id):
            if m.reply_markup:
                await m.delete()
        return
