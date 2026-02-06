import asyncio
import traceback
from uuid import uuid4

from pyrogram import enums

from src.config import ctx
from src.helpers import ButtonUtils, MessageHelpers, Tools, animate_proses
from src.logs import logger


async def savenote_cmd(client, message, langs):

    xx = await animate_proses(message, client.proses, langs)
    rep = message.reply_to_message
    if len(message.command) < 2 or not rep:
        return await xx.edit(langs("notes_need_name").format(client.gagal))
    nama = message.text.split()[1]
    getnotes = await ctx.db.get_var(client.me.id, nama, "notes")
    if getnotes:
        return await xx.edit(langs("note_name_exist").format(client.gagal, nama))
    value = None

    text = rep.text or rep.caption
    entities = rep.entities or rep.caption_entities
    if rep.media and rep.media != enums.MessageMediaType.WEB_PAGE_PREVIEW:
        copy = await Tools.copy_or_download(client, message)
        sent = await client.send_message(ctx.bot.me.username, f"/id {nama}", reply_to_message_id=copy.id)
        await asyncio.sleep(1)
        await sent.delete()
        await copy.delete()
        extract = Tools.dump_entity(text, entities)
        type = ctx.state.get(client.me.id, nama)
        value = {
            "type": type["type"],
            "file_id": type["file_id"],
            "result": extract,
        }
    elif text:
        extract = Tools.dump_entity(text, entities)
        value = {"type": "text", "file_id": "", "result": extract}
    if value:
        await ctx.db.set_var(client.me.id, nama, value, "notes")
        return await xx.edit(langs("note_added").format(client.sukses, nama))
    else:
        return await xx.edit(langs("notes_need_name").format(client.gagal))


async def getnote_cmd(client, message, langs):

    xx = await animate_proses(message, client.proses, langs)

    try:
        if len(message.text.split()) == 2:
            note = message.text.split()[1]
            data = await ctx.db.get_var(client.me.id, note, "notes")
            if not data:
                return await xx.edit(langs("note_notfound").format(client.gagal, note))
            return await getnotes_(client, message, xx, note, data, langs)
        elif len(message.text.split()) == 3 and (message.text.split())[2] in [
            "noformat",
            "raw",
        ]:
            note = message.text.split()[1]
            data = await ctx.db.get_var(client.me.id, note, "notes")
            if not data:
                return await xx.edit(langs("note_notfound").format(client.gagal, note))
            return await get_raw_note(client, message, xx, note, data, langs)
        else:
            return await xx.edit(langs("note_give_name").format(client.gagal))
    except Exception as e:
        return await xx.edit(langs("error").format(client.gagal, str(e)))


async def getnotes_(client, message, xx, note, data, langs):

    thetext = data["result"].get("text")
    uniq = str(uuid4())
    if thetext is not None:
        teks_unformat, button = ButtonUtils.parse_msg_buttons(thetext)

        if button:
            data_key = {"client_id": client.me.id, "note_name": note, "msgid": message.id, "chatid": message.chat.id}
            ctx.state.set(uniq.split("-")[0], uniq.split("-")[0], data_key)
            query = f"inline_notes {uniq.split('-')[0]}"
            try:

                inline = await ButtonUtils.send_inline_bot_result(
                    message,
                    message.chat.id,
                    ctx.bot.me.username,
                    query,
                    reply_to_message_id=MessageHelpers.ReplyCheck(message),
                )
                if inline:
                    return await xx.delete()
            except Exception as e:
                return await xx.edit(langs("error").format(client.gagal, str(e)))
        else:
            type = data["type"]
            file_id = data["file_id"]
            teks_formatted = await Tools.escape_filter(message, teks_unformat, Tools.parse_words, target_chat_id=None)
            if type == "text":
                entities = [Tools.convert_entity(ent) for ent in data["result"].get("entities", [])]
                await xx.delete()

                return await message.edit_or_reply(
                    teks_formatted,
                    entities=entities,
                )
            else:
                pre_senders = {
                    "photo": ctx.bot.send_photo,
                    "voice": ctx.bot.send_voice,
                    "audio": ctx.bot.send_audio,
                    "video": ctx.bot.send_video,
                    "animation": ctx.bot.send_animation,
                    "document": ctx.bot.send_document,
                    "sticker": ctx.bot.send_sticker,
                    "video_note": ctx.bot.send_video_note,
                }
                reply_senders = {
                    "photo": message.reply_photo,
                    "voice": message.reply_voice,
                    "audio": message.reply_audio,
                    "video": message.reply_video,
                    "animation": message.reply_animation,
                    "document": message.reply_document,
                    "sticker": message.reply_sticker,
                    "video_note": message.reply_video_note,
                }
                file_attrs = {
                    "photo": "photo",
                    "voice": "voice",
                    "audio": "audio",
                    "video": "video",
                    "animation": "animation",
                    "document": "document",
                    "sticker": "sticker",
                    "video_note": "video_note",
                }

                try:
                    didel = await pre_senders[type](client.me.id, file_id)
                    async for media in client.search_messages(ctx.bot.username, limit=1):
                        media_obj = getattr(media, file_attrs[type], None)
                        new_fileid = getattr(media_obj, "file_id", None) if media_obj else None
                        break
                    else:
                        new_fileid = None

                    if not new_fileid:
                        return await xx.edit(langs("error_status").format(client.gagal, new_fileid))
                    await ctx.bot.delete_messages(ctx.bot.username, didel.id)
                    kwargs = {"reply_to_message_id": MessageHelpers.ReplyCheck(message)}
                    if type not in ["sticker", "video_note"]:
                        kwargs["caption"] = teks_formatted
                        kwargs["caption_entities"] = [
                            Tools.convert_entity(ent) for ent in data["result"].get("entities", [])
                        ]

                    await reply_senders[type](new_fileid, **kwargs)
                    return await xx.delete()
                except Exception as e:
                    return await xx.edit(langs("error").format(client.gagal, str(e)))
    else:
        type = data["type"]
        file_id = data["file_id"]
        pre_senders = {
            "photo": ctx.bot.send_photo,
            "voice": ctx.bot.send_voice,
            "audio": ctx.bot.send_audio,
            "video": ctx.bot.send_video,
            "animation": ctx.bot.send_animation,
            "document": ctx.bot.send_document,
            "sticker": ctx.bot.send_sticker,
            "video_note": ctx.bot.send_video_note,
        }
        reply_senders = {
            "photo": message.reply_photo,
            "voice": message.reply_voice,
            "audio": message.reply_audio,
            "video": message.reply_video,
            "animation": message.reply_animation,
            "document": message.reply_document,
            "sticker": message.reply_sticker,
            "video_note": message.reply_video_note,
        }
        file_attrs = {
            "photo": "photo",
            "voice": "voice",
            "audio": "audio",
            "video": "video",
            "animation": "animation",
            "document": "document",
            "sticker": "sticker",
            "video_note": "video_note",
        }

        try:
            didel = await pre_senders[type](client.me.id, file_id)
            async for media in client.search_messages(ctx.bot.username, limit=1):
                media_obj = getattr(media, file_attrs[type], None)
                new_fileid = getattr(media_obj, "file_id", None) if media_obj else None
                break
            else:
                new_fileid = None

            if not new_fileid:
                return await message.edit_or_reply(langs("error_status").format(client.gagal, new_fileid))
            await ctx.bot.delete_messages(ctx.bot.username, didel.id)
            kwargs = {"reply_to_message_id": MessageHelpers.ReplyCheck(message)}
            await reply_senders[type](new_fileid, **kwargs)
            return await xx.delete()
        except Exception as e:
            return await xx.edit(langs("error").format(client.gagal, str(e)))


async def get_raw_note(client, message, xx, note, data, langs):
    thetext = data["result"].get("text")
    _, button = ButtonUtils.parse_msg_buttons(thetext)

    pre_senders = {
        "photo": ctx.bot.send_photo,
        "voice": ctx.bot.send_voice,
        "audio": ctx.bot.send_audio,
        "video": ctx.bot.send_video,
        "animation": ctx.bot.send_animation,
        "document": ctx.bot.send_document,
        "sticker": ctx.bot.send_sticker,
        "video_note": ctx.bot.send_video_note,
    }
    reply_senders = {
        "photo": message.reply_photo,
        "voice": message.reply_voice,
        "audio": message.reply_audio,
        "video": message.reply_video,
        "animation": message.reply_animation,
        "document": message.reply_document,
        "sticker": message.reply_sticker,
        "video_note": message.reply_video_note,
    }
    file_attrs = {
        "photo": "photo",
        "voice": "voice",
        "audio": "audio",
        "video": "video",
        "animation": "animation",
        "document": "document",
        "sticker": "sticker",
        "video_note": "video_note",
    }

    try:
        if button:
            type = data["type"]
            file_id = data["file_id"]
            if type == "text":
                return await xx.edit(
                    data["result"].get("text"),
                    parse_mode=enums.ParseMode.DISABLED,
                )
            else:
                if type in pre_senders:
                    disend = await pre_senders[type](
                        client.me.id,
                        file_id,
                        caption=data["result"].get("text"),
                        parse_mode=enums.ParseMode.DISABLED,
                    )
                    async for copy_msg in client.search_messages(ctx.bot.id, limit=1):
                        await copy_msg.copy(message.chat.id, parse_mode=enums.ParseMode.DISABLED)
                        break
                    await xx.delete()
                    return await disend.delete()
        else:
            type = data["type"]
            file_id = data["file_id"]

            if type == "text":
                return await xx.edit(
                    data["result"].get("text"),
                    parse_mode=enums.ParseMode.DISABLED,
                )
            else:
                try:
                    didel = await pre_senders[type](client.me.id, file_id)
                    async for media in client.search_messages(ctx.bot.username, limit=1):
                        media_obj = getattr(media, file_attrs[type], None)
                        new_fileid = getattr(media_obj, "file_id", None) if media_obj else None
                        break
                    else:
                        new_fileid = None

                    if not new_fileid:
                        return await xx.edit(langs("error_status").format(client.gagal, new_fileid))
                    await ctx.bot.delete_messages(ctx.bot.username, didel.id)
                    kwargs = {"reply_to_message_id": MessageHelpers.ReplyCheck(message)}
                    if type not in ["sticker", "video_note"]:
                        kwargs["caption"] = thetext
                        kwargs["parse_mode"] = enums.ParseMode.DISABLED
                        kwargs["caption_entities"] = [
                            Tools.convert_entity(ent) for ent in data["result"].get("entities", [])
                        ]

                    await reply_senders[type](new_fileid, **kwargs)
                    return await xx.delete()
                except Exception as e:
                    return await xx.edit(langs("error").format(client.gagal, str(e)))
    except Exception as er:
        logger.info(f"ERROR: {traceback.format_exc()}")
        return await xx.edit(langs("error").format(client.gagal, str(er)))


async def listnotes_cmd(client, message, langs):

    xx = await animate_proses(message, client.proses, langs)
    getnotes = await ctx.db.all_var(client.me.id, "notes")
    if not getnotes:
        return await xx.edit(langs("notes_empty").format(client.gagal))
    rply = langs("notes_list").format(client.msg)
    for x, data in getnotes.items():
        type = await ctx.db.get_var(client.me.id, x, "notes")
        rply += langs("notes_name").format(x, type["type"])
    return await xx.edit(rply)


async def clearnotes_cmd(client, message, langs):

    args = client.get_arg(message).split(",")

    xx = await animate_proses(message, client.proses, langs)

    if len(args) == 0 or (len(args) == 1 and args[0].strip() == ""):
        return await xx.edit(langs("note_name_to_delete").format(client.gagal))
    if message.command[1] == "all":
        for nama in await ctx.db.all_var(client.me.id, "notes"):
            data = await ctx.db.get_var(client.me.id, nama, "notes")
            await ctx.db.remove_var(client.me.id, nama, "notes")
        return await xx.edit(langs("note_deletedall_sukses").format(client.sukses))
    else:
        gagal_list = []
        sukses_list = []

        for arg in args:
            arg = arg.strip()
            if not arg:
                continue
            data = await ctx.db.get_var(client.me.id, arg, "notes")
            if not data:
                gagal_list.append(arg)
            else:
                await ctx.db.remove_var(client.me.id, arg, "notes")
                sukses_list.append(arg)

        if sukses_list:
            return await xx.edit(langs("note_sukses_delete").format(client.sukses, ", ".join(sukses_list)))

        if gagal_list:
            return await xx.edit(langs("note_gagal_delete").format(client.gagal, ", ".join(gagal_list)))
