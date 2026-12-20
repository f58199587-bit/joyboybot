import asyncio

from pyrogram.types import ReplyKeyboardRemove

from src.config import (
    API_HASH,
    API_ID,
    BOT_NAME,
    DEFAULT_PREFIXES,
    USENAME_OWNER,
    ctx,
    ubot_prefixes,
)
from src.core.clients import BaseClient
from src.helpers import HandlerRegistry, pytgcalls_registry


async def resetuser_needed(client, message, langs):
    query = message.data.split("_")[1]
    if query == "emoji":
        return await reset_emoji(client, message, langs)
    elif query == "prefix":
        return await reset_prefix(client, message, langs)
    elif query == "userbot":
        return await restart_userbot(client, message, langs)
    elif query == "costumtext":
        return await reset_costum_text(client, message, langs)


async def reset_costum_text(client, message, langs):
    user_id = message.from_user.id
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    if user_id not in ctx.session.get_list():
        return await proses.edit(
            "<b>Lu SIAPE BEJIR ???????</b>",
            reply_markup=ReplyKeyboardRemove(),
        )
    try:
        await ctx.db.set_var(user_id, "text_ping", "Ping")
        await ctx.db.set_var(user_id, "text_uptime", "Uptime")
        owner_name = f"<a href=tg://user?id={message.from_user.id}>{message.from_user.first_name} {message.from_user.last_name or ''}</a>"
        await ctx.db.set_var(user_id, "text_owner", f"Owner: {owner_name}")
        await ctx.db.set_var(user_id, "text_ubot", f"{BOT_NAME}")
        await ctx.db.set_var(user_id, "text_gcast", "Proses")
        await ctx.db.set_var(user_id, "text_sukses", "Gcast Sukses")
        await ctx.db.set_var(user_id, "text_help", f"<b>🤖 {BOT_NAME} - {USENAME_OWNER}</b>")
        await asyncio.sleep(1)
        return await proses.edit(langs("reset_text_done").format(client.sukses), reply_markup=ReplyKeyboardRemove())
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)), reply_markup=ReplyKeyboardRemove())


async def reset_emoji(client, message, langs):
    user_id = message.from_user.id
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    if user_id not in ctx.session.get_list():
        return await proses.edit(
            "<b>Lu SIAPE BEJIR ???????</b>",
            reply_markup=ReplyKeyboardRemove(),
        )
    User = ctx.session.get_session(user_id)
    if User:
        try:
            await User.reset_emoji()
            await asyncio.sleep(1)
            return await proses.edit(
                langs("reset_emoji_done").format(client.sukses),
                reply_markup=ReplyKeyboardRemove(),
            )
        except Exception as er:
            return await proses.edit(langs("error").format(client.gagal, str(er)), reply_markup=ReplyKeyboardRemove())


async def reset_prefix(client, message, langs):
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    user_id = message.from_user.id
    if user_id not in ctx.session.get_list():
        return await proses.edit(
            "<b>Lu SIAPE BEJIR ???????</b>",
            reply_markup=ReplyKeyboardRemove(),
        )
    userbot = ctx.session.get_session(user_id)
    if userbot:
        ubot_prefixes[userbot.me.id] = DEFAULT_PREFIXES
        await ctx.db.set_pref(userbot.me.id, DEFAULT_PREFIXES)
        return await proses.edit(
            langs("reset_prefix_done").format(client.sukses, " ".join(DEFAULT_PREFIXES)),
            reply_markup=ReplyKeyboardRemove(),
        )


async def restart_userbot(client, message, langs):
    from pytgcalls import PyTgCalls

    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    user_id = message.from_user.id
    get_id = ctx.session.get_session(user_id)
    if not get_id:
        return await proses.edit(
            "<b>LU SIAPE BEJIRRRR ????????????????</b>",
            reply_markup=ReplyKeyboardRemove(),
        )
    try:
        ctx.session.remove_session(user_id)
        ubotdb = await ctx.db.get_ubot(user_id)
        name = str(ubotdb["name"])
        session_string = str(ubotdb["session_string"])
        kn_client = BaseClient(
            name=name,
            api_id=API_ID,
            api_hash=API_HASH,
            session_string=session_string,
            device_model=BOT_NAME,
            app_version="v15.03.23",
            system_version="Arch Linux",
            plugins={"root": "src.modules"},
        )
        await kn_client.start()
        ctx.session.add_session(kn_client.me.id, kn_client)
        if kn_client.group_call is None:
            kn_client.group_call = PyTgCalls(kn_client)
            pytgcalls_registry.apply_handlers(kn_client.group_call)
        HandlerRegistry.attach_handlers(kn_client)
        prefix = await ctx.db.get_pref(kn_client.me.id)
        if not prefix:
            prefix = DEFAULT_PREFIXES
        ubot_prefixes[kn_client.me.id] = prefix

        return await proses.edit(
            langs("restart_ubot_done").format(
                client.sukses, kn_client.me.first_name, kn_client.me.last_name or "", kn_client.me.id
            ),
            reply_markup=ReplyKeyboardRemove(),
        )

    except Exception as error:
        return await proses.edit(langs("error").format(client.gagal, str(error)), reply_markup=ReplyKeyboardRemove())
