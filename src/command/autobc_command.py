import asyncio
import traceback
from datetime import datetime
from uuid import uuid4

from src.config import AUTOBC_STATUS, ctx
from src.helpers import AutoBroadcastHandler, ButtonUtils, animate_proses

from .spambot_command import spam_bot

LT = []


async def text_autogcast(client):
    auto_text_vars = await ctx.db.get_var(client.me.id, "AUTO_GCAST")
    if not auto_text_vars:
        return []
    list_ids = [int(data["message_id"]) for data in auto_text_vars]
    list_text = []
    for ids in list_ids:
        msg = await client.get_messages("me", ids)
        text = msg.text or msg.caption

        list_text.append(text)
    return list_text


async def add_auto_text(message):
    client = message._client
    auto_text = await ctx.db.get_var(client.me.id, "AUTO_GCAST") or []
    rep = message.reply_to_message
    logs = "me"

    type_mapping = {
        "text": rep.text,
        "photo": rep.photo,
        "voice": rep.voice,
        "audio": rep.audio,
        "video": rep.video,
        "video_note": rep.video_note,
        "animation": rep.animation,
        "sticker": rep.sticker,
        "document": rep.document,
        "contact": rep.contact,
    }

    for media_type, media in type_mapping.items():
        if media:
            copied = await rep.copy(logs)
            auto_text.append(
                {
                    "type": media_type,
                    "message_id": copied.id,
                }
            )
            await ctx.db.set_var(client.me.id, "AUTO_GCAST", auto_text)
            break


async def autobc_cmd(client, message, langs):

    autobroadcast = AutoBroadcastHandler()

    msg = await animate_proses(message, client.proses, langs)
    type, value = client.extract_type_and_text(message)
    reply = message.reply_to_message
    auto_text_vars = await ctx.db.get_var(client.me.id, "AUTO_GCAST")
    if type == "on":
        if not auto_text_vars:
            return await msg.edit(langs("autobc_need_text").format(client.gagal))
        await ctx.db.set_var(client.me.id, "AUTOBC", True)
        if client.me.id not in AUTOBC_STATUS:
            AUTOBC_STATUS.append(client.me.id)
            await ctx.task_manager.create_task(autobroadcast.sending_message(client), name=f"autobc_{client.me.id}")
        return await msg.edit(langs("autobc_turned").format(client.sukses, type))
    elif type == "off":
        try:
            AUTOBC_STATUS.remove(client.me.id)
        except Exception:
            pass
        await ctx.db.remove_var(client.me.id, "AUTOBC")
        return await msg.edit(langs("autobc_turned").format(client.gagal, type))
    elif type == "add":
        if not reply:
            return await msg.edit(langs("autobc_need_text").format(client.gagal))
        await add_auto_text(message)
        return await msg.edit(langs("autobc_saved").format(client.sukses))

    elif type == "delay":
        await ctx.db.set_var(client.me.id, "DELAY_GCAST", value)
        return await msg.edit(langs("autobc_delay").format(client.sukses, value))

    elif type == "del":
        if not value:
            return await msg.edit(langs("autobc_del_need_value").format(client.gagal))
        if value == "all":
            await ctx.db.set_var(client.me.id, "AUTO_GCAST", [])
            return await msg.edit(langs("autobc_deleted_all").format(client.sukses))
        try:
            value = int(value) - 1
            auto_text_vars.pop(value)
            await ctx.db.set_var(client.me.id, "AUTO_GCAST", auto_text_vars)
            return await msg.edit(langs("autobc_deleted").format(client.sukses, value + 1))
        except Exception as error:
            return await msg.edit(langs("error").format(client.gagal, str(error)))

    elif type == "get":
        if not auto_text_vars:
            return await msg.edit(langs("autobc_empty").format(client.gagal))
        txt = langs("autobc_list").format(client.sukses)
        data = await text_autogcast(client)
        for num, x in enumerate(data, 1):
            txt += f"{num}: {x}\n\n"
        return await msg.edit(txt)

    elif type == "status":
        status = await ctx.db.get_var(client.me.id, "AUTOBC")
        delay = await ctx.db.get_var(client.me.id, "DELAY_GCAST") or 300
        msgs = await ctx.db.get_var(client.me.id, "AUTO_GCAST") or []
        rounds = await ctx.db.get_var(client.me.id, "ROUNDS") or 0
        last_broadcast = await ctx.db.get_var(client.me.id, "LAST_TIME") or 0
        status_text = langs("active").format(client.sukses) if status else langs("deactive").format(client.gagal)
        last_broadcast_time = (
            f"<code>{datetime.utcfromtimestamp(last_broadcast).strftime('%Y-%m-%d %H:%M:%S')} UTC</code>"
            if last_broadcast
            else langs("autobc_not_running")
        )
        total_groups = await ctx.db.get_var(client.me.id, "SUCCES_GROUP") or 0
        return await msg.edit(
            langs("autobc_status").format(status_text, total_groups, delay, len(msgs), rounds, last_broadcast_time)
        )

    elif type == "limit":
        if value == "off":
            if client.me.id in LT:
                LT.remove(client.me.id)
                return await msg.edit(langs("autobc_limit").format(client.sukses, value))
            else:
                return await msg.delete()

        elif value == "on":
            if client.me.id not in LT:
                LT.append(client.me.id)
                await msg.edit(langs("autobc_limit").format(client.sukses, value))
                while client.me.id in LT:
                    for x in range(2):
                        await spam_bot(client, message, langs)
                        await asyncio.sleep(5)
                    await asyncio.sleep(1200)
            else:
                return await msg.delete()
        else:
            return await msg.edit(langs("valid_command").format(client.gagal))
    elif type == "topic":
        try:
            if not value:
                return await msg.edit(langs("autobc_topic_need_value").format(client.gagal, message.text.split()[0]))
            try:
                info_chat = await client.get_chat(value)
            except Exception as error:
                return await msg.edit(langs("error").format(client.gagal, str(error)))
            if info_chat.is_forum:
                try:
                    uniq = str(uuid4())
                    _data_inline = {
                        "idm": id(message),
                        "chat_id": info_chat.id,
                        "client_id": client.me.id,
                    }
                    ctx.state.set(uniq.split("-")[0], "chose_topic", _data_inline)
                    inline = await ButtonUtils.send_inline_bot_result(
                        message,
                        message.chat.id,
                        ctx.bot.me.username,
                        f"inline_settopic {uniq.split('-')[0]}",
                    )
                    if inline:
                        return await msg.delete()
                except Exception as e:
                    return await msg.edit(langs("error").format(client.gagal, str(e)))
            else:
                return await msg.edit(langs("chat_not_forum").format(client.gagal))
        except Exception:
            print(traceback.format_exc())

    else:
        return await msg.edit(langs("valid_command").format(client.gagal))
