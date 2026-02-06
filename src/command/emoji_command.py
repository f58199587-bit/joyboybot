from pyrogram import types
from pyrogram.enums import ChatType

from src.config import ctx
from src.helpers import animate_proses


async def id_cmd(client, message, langs):
    chat = message.chat
    your_id = message.from_user if message.from_user else message.sender_chat
    message_id = message.id
    reply = message.reply_to_message

    text = langs("message_id").format(message_id)
    text += langs("message_usrid").format(your_id.id)
    text += langs("message_chatid").format(chat.id)

    if reply:
        text += langs("reply_section_header")
        text += langs("reply_message_id").format(reply.id)

        replied_user_id = reply.from_user.id if reply.from_user else reply.sender_chat.id if reply.sender_chat else None
        if replied_user_id:
            text += langs("reply_user_id").format(replied_user_id)

        if reply.entities:
            for entity in reply.entities:
                if entity.custom_emoji_id:
                    text += langs("emoji_id").format(entity.custom_emoji_id)

        if reply.photo:
            text += langs("photo_file_id").format(reply.photo.file_id)
        elif reply.video:
            text += langs("video_file_id").format(reply.video.file_id)
        elif reply.sticker:
            text += langs("sticker_file_id").format(reply.sticker.file_id)
        elif reply.animation:
            text += langs("gif_file_id").format(reply.animation.file_id)
        elif reply.document:
            text += langs("document_file_id").format(reply.document.file_id)

    if len(message.command) == 2:
        try:
            split = message.text.split(None, 1)[1].strip()
            info_chat = await client.get_chat(split)

            if info_chat.type in [ChatType.SUPERGROUP, ChatType.GROUP]:
                text += langs("mentioned_group").format(info_chat.id)
            elif info_chat.type == ChatType.CHANNEL:
                text += langs("mentioned_channel").format(info_chat.id)
            elif info_chat.type == ChatType.PRIVATE:
                text += langs("mentioned_user").format(info_chat.id)
            elif info_chat.type == ChatType.BOT:
                text += langs("mentioned_bot").format(info_chat.id)

        except Exception as er:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(er)))

    return await message.edit_or_reply(
        text,
        disable_web_page_preview=True,
    )


async def setemoji_cmd(client, message, langs):
    prem = client.me.is_premium
    pros = await animate_proses(message, client.proses, langs)

    if message.command[0] == "getemoji":
        emoji_info = langs("current_emojis").format(
            ping=client.ping,
            msg=client.msg,
            sukses=client.sukses,
            gagal=client.gagal,
            proses=client.proses,
            warn=client.warn,
            block=client.block,
            owner=client.owner,
            uptime=client.uptime,
            robot=client.robot,
            klip=client.klip,
            net=client.net,
            up=client.up,
            down=client.down,
            speed=client.speed,
            profil=client.profil,
        )
        return await pros.edit(emoji_info)

    elif len(message.command) < 2:
        return await pros.edit(langs("setemoji_format").format(client.gagal, message.text.split()[0]))
    variable = message.command[1].lower() if len(message.command) > 1 else None

    if variable == "status":
        return await set_emoji_status(client, message, pros, langs)

    elif variable == "emoji":
        if len(message.command) < 3:
            return await pros.edit(langs("provide_on_off").format(client.gagal))

        value = " ".join(message.command[2:])

        if value == "on":
            if not await ctx.db.get_var(client.me.id, "status_emoji"):
                return await pros.edit(langs("emoji_already_enabled").format(client.sukses))
            await ctx.db.remove_var(client.me.id, "status_emoji")
            return await pros.edit(langs("emoji_enabled").format(client.sukses))

        elif value == "off":
            if await ctx.db.get_var(client.me.id, "status_emoji"):
                return await pros.edit(langs("emoji_already_disabled").format(client.sukses))
            await ctx.db.set_var(client.me.id, "status_emoji", True)
            return await pros.edit(langs("emoji_disabled").format(client.sukses))

        else:
            return await pros.edit(langs("invalid_on_off").format(client.gagal))

    value = None
    emoji_id = None

    if message.reply_to_message:
        value = message.reply_to_message.text or message.reply_to_message.caption
        if prem and message.reply_to_message.entities:
            for entity in message.reply_to_message.entities:
                if entity.custom_emoji_id:
                    emoji_id = entity.custom_emoji_id
                    break
    elif len(message.command) >= 3:
        value = " ".join(message.command[2:])
        if prem and message.entities:
            for entity in message.entities:
                if entity.custom_emoji_id:
                    emoji_id = entity.custom_emoji_id
                    break

    valid_variables = [
        "ping",
        "msg",
        "warn",
        "block",
        "proses",
        "gagal",
        "sukses",
        "profil",
        "owner",
        "robot",
        "klip",
        "net",
        "up",
        "down",
        "speed",
        "uptime",
    ]

    if not variable or variable not in valid_variables or (not value and variable != "status"):
        return await pros.edit(langs("query_not_found").format(client.gagal))

    if prem and emoji_id:
        await ctx.db.set_var(client.me.id, f"emo_{variable}", emoji_id)
        return await pros.edit(langs("emoji_set_with_id").format(client.sukses, variable.capitalize(), emoji_id, value))
    else:
        await ctx.db.set_var(client.me.id, f"emo_{variable}", value)
        return await pros.edit(langs("emoji_set").format(client.sukses, variable.capitalize(), value))


async def set_emoji_status(client, message, pros, langs):
    prem = client.me.is_premium
    if not prem:
        return await pros.edit(langs("premium_required").format(client.gagal))

    rep = message.reply_to_message
    if not rep:
        rep = message

    emoji_id = None

    if rep.entities:
        for entity in rep.entities:
            if entity.custom_emoji_id:
                emoji_id = entity.custom_emoji_id
    else:
        return await pros.edit(langs("reply_premium_emoji").format(client.gagal))

    if prem is True:
        if emoji_id:
            await client.set_emoji_status(types.EmojiStatus(custom_emoji_id=emoji_id))
            return await pros.edit(langs("status_emoji_set").format(client.sukses, emoji_id))
    else:
        return await pros.edit(langs("not_premium_user").format(client.gagal))
