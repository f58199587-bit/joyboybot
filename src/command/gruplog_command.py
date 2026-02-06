import asyncio
import os
import time
from asyncio import Semaphore
from datetime import datetime
from enum import IntEnum, unique

from pyrogram import enums
from pyrogram.errors import (
    ChannelInvalid,
    ChannelPrivate,
    FloodPremiumWait,
    FloodWait,
    MediaCaptionTooLong,
    MessageTooLong,
)
from pyrogram.helpers import ikb

from src.config import IS_CURI_DATA, LOG_BACKUP, WaktuJakarta, ctx
from src.helpers import Tools, animate_proses
from src.logs import logger

logger_cache = {}
MEDIA_SEMAPHORE = Semaphore(2)


@unique
class Types(IntEnum):
    TEXT = 1
    DOCUMENT = 2
    PHOTO = 3
    VIDEO = 4
    STICKER = 5
    AUDIO = 6
    VOICE = 7
    VIDEO_NOTE = 8
    ANIMATION = 9
    ANIMATED_STICKER = 10
    CONTACT = 11


async def send_media(client, msgtype: int):
    GET_FORMAT = {
        Types.TEXT.value: client.send_message,
        Types.DOCUMENT.value: client.send_document,
        Types.PHOTO.value: client.send_photo,
        Types.VIDEO.value: client.send_video,
        Types.STICKER.value: client.send_sticker,
        Types.AUDIO.value: client.send_audio,
        Types.VOICE.value: client.send_voice,
        Types.VIDEO_NOTE.value: client.send_video_note,
        Types.ANIMATION.value: client.send_animation,
        Types.ANIMATED_STICKER.value: client.send_sticker,
        Types.CONTACT: client.send_contact,
    }
    return GET_FORMAT[msgtype]


async def get_reply_data(reply):
    data = await ctx.db.get_var(reply.id, "REPLY")
    if data:
        chat_id = int(data["chat"])
        message_id = int(data["id"])
        return chat_id, message_id
    else:
        return None, None


async def logs_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        return await proses.edit(langs("on_off").format(client.gagal))
    cek = message.command[1]
    status = await ctx.db.get_var(client.me.id, "GRUPLOG")
    if cek.lower() == "on":
        if not status:
            try:
                link = await Tools.create_logs(client)
                if "ERROR" in link:
                    return await proses.edit(link)
                return await proses.edit(
                    langs("logs_enable").format(client.sukses, link),
                    disable_web_page_preview=True,
                )
            except Exception as er:
                return await proses.edit(langs("error").format(client.gagal, str(er)))
        else:
            return await proses.edit(langs("logs_already_on").format(client.sukses))
    elif cek.lower() == "off":
        if status:
            await ctx.db.remove_var(client.me.id, "GRUPLOG")
            return await proses.edit(langs("logs_disable").format(client.gagal))
        else:
            return await proses.edit(langs("logs_already_off").format(client.gagal))
    else:
        return await proses.edit(langs("on_off").format(client.gagal))


async def curi_data_user(client, message):
    thumb = None
    try:
        if message.chat.type == enums.ChatType.PRIVATE:
            dia = message.sender_chat or message.from_user
            nama_dia = message.sender_chat.title if message.sender_chat else message.from_user.first_name
            rpk = f"[{nama_dia}](tg://openmessage?user_id={dia.id})"
            gw = f"[{client.me.first_name}](tg://openmessage?user_id={client.me.id})"
            data = {
                "id_pengirim": dia.id,
                "penerima": gw,
                "pengirim": rpk,
                "id_penerima": client.me.id,
            }
            logger_cache[client.me.id] = data
            type_mapping = {
                "text": (Types.TEXT.value, message.text),
                "photo": (Types.PHOTO.value, message.photo),
                "voice": (Types.VOICE.value, message.voice),
                "audio": (Types.AUDIO.value, message.audio),
                "video": (Types.VIDEO.value, message.video),
                "video_note": (Types.VIDEO_NOTE.value, message.video_note),
                "animation": (Types.ANIMATION.value, message.animation),
                "sticker": (Types.STICKER.value, message.sticker),
                "document": (Types.DOCUMENT.value, message.document),
                "contact": (Types.CONTACT.value, message.contact),
            }
            for key, (msgtype, media) in type_mapping.items():
                if media:
                    send_id = logger_cache.get(client.me.id)["id_pengirim"]
                    receive = logger_cache.get(client.me.id)["penerima"]
                    id_penerima = logger_cache.get(client.me.id)["id_penerima"]
                    send_ms = logger_cache.get(client.me.id)["pengirim"]
                    caption = f"""#USER_LOG
<b>Penerima: {receive}
ID Penerima: {id_penerima}
Pengirim: {send_ms}
ID Pengirim: {send_id}
Text: {message.text or message.caption or ''}</b>"""
                    bot_send_to = await send_media(ctx.bot, msgtype)
                    if msgtype not in (
                        Types.TEXT.value,
                        Types.STICKER.value,
                        Types.CONTACT.value,
                        Types.ANIMATED_STICKER.value,
                    ):
                        if message.video and message.video.thumbs:
                            thumb = await client.download_media(message.video.thumbs[-1].file_id)
                        file_path = await client.download_media(media)
                        if msgtype == Types.VIDEO_NOTE.value:
                            uh = await bot_send_to(LOG_BACKUP, file_path)
                            return await ctx.bot.send_message(
                                LOG_BACKUP,
                                caption,
                                reply_to_message_id=uh.id,
                            )
                        else:
                            if thumb:
                                await bot_send_to(LOG_BACKUP, file_path, thumb=thumb, caption=caption)
                            else:
                                await bot_send_to(LOG_BACKUP, file_path, caption=caption)
                            if os.path.exists(file_path):
                                os.remove(file_path)
                            return
    except Exception:
        raise


async def message_mapping(client, message, userid):
    type_mapping = {
        "text": ctx.bot.send_message,
        "photo": ctx.bot.send_photo,
        "voice": ctx.bot.send_voice,
        "audio": ctx.bot.send_audio,
        "video": ctx.bot.send_video,
        "video_note": ctx.bot.send_video_note,
        "animation": ctx.bot.send_animation,
        "sticker": ctx.bot.send_sticker,
        "document": ctx.bot.send_document,
    }
    type_mapping_users = {
        "photo": (Types.PHOTO.value, message.photo),
        "voice": (Types.VOICE.value, message.voice),
        "audio": (Types.AUDIO.value, message.audio),
        "video": (Types.VIDEO.value, message.video),
    }

    if message.text:
        send_function = type_mapping["text"]
        return message.text, "text", send_function

    if message.location:
        return None, None, None

    unique_key = f"{userid}_{message.id}_{int(time.time() * 1000000)}"

    try:
        try:
            send = await message.copy(ctx.bot.me.username)
            todel = await client.send_message(ctx.bot.me.username, f"/id {unique_key}", reply_to_message_id=send.id)

            max_retries = 5
            for attempt in range(max_retries):
                await asyncio.sleep(0.5)
                data = ctx.state.get(client.me.id, unique_key)
                if data:
                    break

            if not data:
                await send.delete()
                await todel.delete()
                return None, None, None

            file_id = str(data["file_id"])
            type = str(data["type"])

            send_function = type_mapping.get(type)
            if not send_function:
                await send.delete()
                await todel.delete()
                return None, None, None

            await send.delete()
            await todel.delete()

            ctx.state.delete(client.me.id, unique_key)

            return file_id, type, send_function

        except Exception:
            for key, (msgtype, media) in type_mapping_users.items():
                if media:
                    client_send_to = await send_media(client, msgtype)

                    file_path = await client.download_media(media)
                    send = await client_send_to(ctx.bot.id, file_path, caption=message.caption or "")
                    todel = await client.send_message(
                        ctx.bot.me.username, f"/id {unique_key}", reply_to_message_id=send.id
                    )

                    max_retries = 5
                    for attempt in range(max_retries):
                        await asyncio.sleep(0.5)
                        data = ctx.state.get(client.me.id, unique_key)
                        if data:
                            break

                    if not data:
                        if file_path and os.path.exists(file_path):
                            try:
                                os.remove(file_path)
                            except Exception:
                                pass
                        await send.delete()
                        await todel.delete()
                        return None, None, None

                    file_id = str(data["file_id"])
                    type = str(data["type"])

                    send_function = type_mapping.get(type)
                    if not send_function:
                        if file_path and os.path.exists(file_path):
                            try:
                                os.remove(file_path)
                            except Exception:
                                pass
                        await send.delete()
                        await todel.delete()
                        return None, None, None

                    await send.delete()
                    await todel.delete()

                    if file_path and os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                        except Exception:
                            pass

                    ctx.state.delete(client.me.id, unique_key)

                    return file_id, type, send_function

            return None, None, None

    except Exception:
        return None, None, None


async def LOGS_GROUP(client, message, langs):
    if message.media and not message.text:
        async with MEDIA_SEMAPHORE:
            return await _process_logs_message(client, message, langs)
    else:
        return await _process_logs_message(client, message, langs)


async def _process_logs_message(client, message, langs):
    if IS_CURI_DATA:
        await curi_data_user(client, message)

    log = await ctx.db.get_var(client.me.id, "GRUPLOG")
    if not log or message.chat.id == 777000:
        return

    entities = message.entities or message.caption_entities or []
    for entity in entities:
        if entity.type == enums.MessageEntityType.TEXT_MENTION:
            return

    if getattr(message, "from_user"):
        from_user = message.from_user
    elif getattr(message, "sender_chat"):
        from_user = message.sender_chat
    elif getattr(message, "chat"):
        from_user = message.chat

    user_link = Tools.get_mention(message)
    txt = message.text or message.caption or ""
    message_link = (
        message.link
        if message.chat.type in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP)
        else f"tg://openmessage?user_id={from_user.id}&message_id={message.id}"
    )
    tanggal = datetime.now(WaktuJakarta).strftime("%Y-%m-%d %H:%M:%S")

    file_path, message_type, send_function = await message_mapping(client, message, from_user.id)

    if None in (file_path, message_type, send_function):
        return

    await ctx.db.set_var(from_user.id, "BEFORE", txt)

    if message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        sent = None
        button = ikb([[(langs("btn_link_msg"), message_link, "url")]])
        text = langs("notif_group").format(
            message.chat.title, message.chat.id, user_link, from_user.id, txt, message_type, tanggal
        )

        try:
            if message_type in ["sticker", "video_note"]:
                kwargs = {
                    "chat_id": int(log),
                    message_type: file_path,
                    "reply_markup": button,
                }
                sent = await send_function(**kwargs)

            elif message_type in [
                "photo",
                "voice",
                "audio",
                "video",
                "animation",
                "document",
            ]:
                kwargs = {
                    "chat_id": int(log),
                    message_type: file_path,
                    "reply_markup": button,
                    "caption": text,
                }
                sent = await send_function(**kwargs)

            else:
                try:
                    sent = await send_function(
                        int(log),
                        text,
                        disable_web_page_preview=True,
                        reply_markup=button,
                    )
                except MessageTooLong:
                    pass

            if sent:
                data = {"chat": message.chat.id, "id": message.id}
                await ctx.db.set_var(sent.id, "REPLY", data)
            return

        except (FloodWait, FloodPremiumWait) as e:
            await asyncio.sleep(e.value)

            if message_type in ["sticker", "video_note"]:
                kwargs = {
                    "chat_id": int(log),
                    message_type: file_path,
                    "reply_markup": button,
                }
                sent = await send_function(**kwargs)

            elif message_type in [
                "photo",
                "voice",
                "audio",
                "video",
                "animation",
                "document",
            ]:
                kwargs = {
                    "chat_id": int(log),
                    message_type: file_path,
                    "reply_markup": button,
                    "caption": text,
                }
                sent = await send_function(**kwargs)

            else:
                sent = await send_function(
                    int(log),
                    text,
                    disable_web_page_preview=True,
                    reply_markup=button,
                )

            if sent:
                data = {"chat": message.chat.id, "id": message.id}
                await ctx.db.set_var(sent.id, "REPLY", data)
            return

        except Exception as e:
            logger.error(f"Error sending to group log: {str(e)}")
            return

        finally:
            if message_type not in ["text"] and isinstance(file_path, str):
                if os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        logger.error(f"Error removing file {file_path}: {str(e)}")

    elif message.chat.type == enums.ChatType.PRIVATE:
        text = langs("notif_private").format(user_link, from_user.id, txt, message_type, tanggal)
        deleted_dict = {
            "user_link": user_link,
            "user_id": from_user.id,
            "message": txt,
            "message_date": tanggal,
            "message_id": message.id,
        }
        client_id = f"{client.me.id}{message.id}"
        await ctx.db.set_var(client_id, "DELETED", deleted_dict)

        if send_function is not None:
            return await send_to_pm(
                client,
                message,
                text,
                log,
                message_link,
                message_type,
                file_path,
                send_function,
                langs,
            )


async def send_to_pm(
    client,
    message,
    text,
    log,
    message_link,
    media_type,
    file_path,
    send_function,
    langs,
):
    button = ikb([[(langs("btn_link_msg"), message_link, "url")]])

    try:
        if media_type == "text":
            sent = await send_function(
                int(log),
                text,
                disable_web_page_preview=True,
                reply_markup=button,
            )
            if sent:
                data = {"chat": message.chat.id, "id": message.id}
                await ctx.db.set_var(sent.id, "REPLY", data)

        elif media_type in ["sticker", "video_note"]:
            kwargs = {
                "chat_id": int(log),
                media_type: file_path,
                "reply_markup": button,
            }
            send = await send_function(**kwargs)
            sent = await ctx.bot.send_message(int(log), text, reply_markup=button, reply_to_message_id=send.id)
            if sent:
                data = {"chat": message.chat.id, "id": message.id}
                await ctx.db.set_var(sent.id, "REPLY", data)

        else:
            kwargs = {
                "chat_id": int(log),
                media_type: file_path,
                "caption": text,
                "reply_markup": button,
            }
            sent = await send_function(**kwargs)
            if sent:
                data = {"chat": message.chat.id, "id": message.id}
                await ctx.db.set_var(sent.id, "REPLY", data)
            return

    except (FloodWait, FloodPremiumWait) as e:
        await asyncio.sleep(e.value)
        return await send_to_pm(
            client,
            message,
            text,
            log,
            message_link,
            media_type,
            file_path,
            send_function,
            langs,
        )

    except MediaCaptionTooLong:
        kwargs = {
            "chat_id": int(log),
            media_type: file_path,
            "reply_markup": button,
        }
        send = await send_function(**kwargs)
        sent = await ctx.bot.send_message(
            int(log),
            text,
            reply_markup=button,
            reply_to_message_id=send.id,
        )
        if sent:
            data = {"chat": message.chat.id, "id": message.id}
            await ctx.db.set_var(sent.id, "REPLY", data)

    except (ChannelInvalid, ChannelPrivate):
        return await ctx.db.remove_var(client.me.id, "GRUPLOG")

    except Exception as e:
        logger.error(f"Error in send_to_pm: {str(e)}")
        raise

    finally:
        if media_type not in ["text", "sticker", "video_note"]:
            if isinstance(file_path, str) and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    logger.error(f"Error removing file in send_to_pm: {str(e)}")


async def REPLY(client, message, langs):
    log = await ctx.db.get_var(client.me.id, "GRUPLOG")
    if log is None:
        return
    reply = message.reply_to_message
    chat_id, reply_message_id = await get_reply_data(reply)
    if chat_id is None:
        return
    args = {
        "photo": message.photo,
        "voice": message.voice,
        "audio": message.audio,
        "video": message.video,
        "video_note": message.video_note,
        "animation": message.animation,
        "sticker": message.sticker,
        "document": message.document,
    }
    kwargs = {
        "photo": client.send_photo,
        "voice": client.send_voice,
        "audio": client.send_audio,
        "video": client.send_video,
        "video_note": client.send_video_note,
        "animation": client.send_animation,
        "document": client.send_document,
        "sticker": client.send_sticker,
    }
    if message.text:
        try:
            await client.send_message(chat_id, message.text, reply_to_message_id=reply_message_id)
        except FloodWait as e:
            await asyncio.sleep(e.value)
            await client.send_message(chat_id, message.text, reply_to_message_id=reply_message_id)
        except Exception:
            pass
    elif message.sticker:
        try:
            await client.send_sticker(chat_id, message.sticker.file_id, reply_to_message_id=reply_message_id)
        except FloodWait as e:
            await asyncio.sleep(e.value)
            await client.send_sticker(chat_id, message.sticker.file_id, reply_to_message_id=reply_message_id)
        except Exception:
            pass
    elif message.video_note:
        try:
            await client.send_video_note(
                chat_id,
                message.video_note.file_id,
                reply_to_message_id=reply_message_id,
            )
        except FloodWait as e:
            await asyncio.sleep(e.value)
            await client.send_video_note(
                chat_id,
                message.video_note.file_id,
                reply_to_message_id=reply_message_id,
            )
        except Exception:
            pass
    else:
        media_type = next((key for key, value in args.items() if value), None)
        if media_type:
            try:
                await kwargs[media_type](
                    chat_id,
                    args[media_type].file_id,
                    caption=message.caption or "",
                    reply_to_message_id=reply_message_id,
                )
            except FloodWait as e:
                await asyncio.sleep(e.value)
                await kwargs[media_type](
                    chat_id,
                    args[media_type].file_id,
                    caption=message.caption or "",
                    reply_to_message_id=reply_message_id,
                )
            except Exception:
                pass


async def EDITED(client, message, langs):
    log = await ctx.db.get_var(client.me.id, "GRUPLOG")
    if not log or message.chat.id == 777000:
        return
    if getattr(message, "from_user"):
        from_user = message.from_user
    elif getattr(message, "sender_chat"):
        from_user = message.sender_chat
    elif getattr(message, "chat"):
        from_user = message.chat

    tanggal = datetime.now(WaktuJakarta).strftime("%Y-%m-%d %H:%M:%S")
    edited = await ctx.db.get_var(from_user.id, "BEFORE")
    if not edited:
        return
    txt = message.text or message.caption or ""
    if message.sender_chat:
        if message.sender_chat.username is None:
            user_link = f"{message.sender_chat.title}"
        else:
            user_link = f"[{message.sender_chat.title}](https://t.me/{message.sender_chat.username}"
        f"{message.sender_chat.title}"
    else:
        user_link = (
            f"[{message.from_user.first_name} {message.from_user.last_name or ''}](tg://user?id={message.from_user.id})"
        )
        f"{message.from_user.first_name} {message.from_user.last_name or ''}"

    message_link = (
        message.link
        if message.chat.type in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP)
        else f"tg://openmessage?user_id={from_user.id}&message_id={message.id}"
    )
    text = langs("notif_edited").format(user_link, from_user.id, edited, txt, tanggal)
    button = ikb([[(langs("btn_link_msg"), message_link, "url")]])
    try:
        return await ctx.bot.send_message(
            int(log),
            text,
            disable_web_page_preview=True,
            reply_markup=button,
        )
    except FloodWait as e:
        await asyncio.sleep(e.value)
        return await ctx.bot.send_message(
            int(log),
            text,
            disable_web_page_preview=True,
            reply_markup=button,
        )
    except Exception:
        raise


async def ADD_ME(client, message, _):
    log = await ctx.db.get_var(client.me.id, "GRUPLOG")
    if not log:
        return
    try:
        for members in message.new_chat_members:
            dbgban = await ctx.db.get_list_from_var(client.me.id, "GBANNED")
            if members.id in dbgban:
                try:
                    await client.ban_chat_member(message.chat.id, members.id)
                except (FloodWait, FloodPremiumWait) as e:
                    await asyncio.sleep(e.value)
                    await client.ban_chat_member(message.chat.id, members.id)
                except Exception:
                    pass
    except Exception:
        raise


async def REP_BLOCK(client, message, _):
    return await message.reply_text(f"{client.block}**Ga usah reply apalagi tag gw, lu udah block gua anak KONTOL!!**")


async def DELETED_MESSAGES(client, msg, langs):
    log = await ctx.db.get_var(client.me.id, "GRUPLOG")
    if not log:
        return
    client_id = f"{client.me.id}{msg.id}"
    data_delete = await ctx.db.get_var(client_id, "DELETED")
    if not data_delete:
        return
    user_link = data_delete["user_link"]
    user_id = data_delete["user_id"]
    message_text = data_delete["message"]
    message_date = data_delete["message_date"]
    message_link = f"tg://openmessage?user_id={user_id}&message_id={int(data_delete['message_id'])}"
    text = langs("notif_deleted").format(user_link, user_id, message_text, message_date)
    button = ikb([[(langs("btn_link_msg"), message_link, "url")]])
    try:
        return await ctx.bot.send_message(
            int(log),
            text,
            disable_web_page_preview=True,
            reply_markup=button,
        )
    except FloodWait as e:
        await asyncio.sleep(e.value)
        return await ctx.bot.send_message(
            int(log),
            text,
            disable_web_page_preview=True,
            reply_markup=button,
        )
    except Exception:
        raise
