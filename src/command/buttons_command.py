import asyncio
import uuid

from pyrogram import enums

from src.config import ctx
from src.helpers import ButtonUtils, Tools


async def buttonch_cmd(client, message, langs):
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    rep = message.reply_to_message
    if not rep and len(message.command) < 2:
        return await proses.edit(langs("reply_needed").format(client.gagal))
    ctx.state.set(client.me.id, "edit_reply_markup", rep.text)
    link = message.text.split(None, 1)[1]
    await client.send_message(ctx.bot.me.username, f"/button {link}")
    return await proses.edit("Done")


async def button_cmd(client, message, langs):
    reply = message.reply_to_message
    if not reply:
        return await message.edit_or_reply(langs("reply_format_button").format(client.gagal))
    text = reply.text or reply.caption
    if not text or text is None:
        return await message.edit_or_reply(langs("reply_format_button").format(client.gagal))
    chat_id = message.chat.id if len(message.command) < 2 else message.text.split()[1]
    uniqs = uuid.uuid4().hex[:5]
    if reply.media and reply.media != enums.MessageMediaType.WEB_PAGE_PREVIEW:
        copy = await Tools.copy_or_download(client, message)
        sent = await client.send_message(ctx.bot.me.username, f"/id button_media:{uniqs}", reply_to_message_id=copy.id)
        await asyncio.sleep(1)
        await sent.delete()
        await copy.delete()
        type = ctx.state.get(client.me.id, f"button_media:{uniqs}")
        value = {
            "type": type["type"],
            "file_id": type["file_id"],
            "result": text,
        }
    elif reply.text:
        value = {"type": "text", "file_id": "", "result": text}
    ctx.state.set(uniqs, uniqs, value)
    _, keyboard = ButtonUtils.parse_msg_buttons(text)
    try:
        if keyboard:
            try:
                inline = await ButtonUtils.send_inline_bot_result(
                    message, chat_id, ctx.bot.me.username, f"make_button {uniqs}"
                )
                if inline:
                    return await message.delete()
            except Exception as er:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))
        return await message.edit_or_reply(langs("reply_format_button").format(client.gagal))
    except IndexError:
        return await message.edit_or_reply(
            langs("reply_format_button").format(client.gagal),
        )
