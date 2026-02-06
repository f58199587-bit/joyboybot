import asyncio
from uuid import uuid4

from pyrogram.enums import ChatType, MessageMediaType, ParseMode

from src.config import BOT_NAME, SUDO_OWNERS, ctx
from src.helpers import ButtonUtils, Tools, animate_proses

flood = {}
flood2 = {}

LIMIT = 5


def _safe_lower(s: str) -> str:
    return s.strip().lower() if isinstance(s, str) else ""


def _is_on_value(val: str) -> bool:
    return _safe_lower(val) in ("on", "true")


def _is_off_value(val: str) -> bool:
    return _safe_lower(val) in ("off", "false")


async def pmpermit_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    try:
        _, variable = message.command[:2]
    except ValueError:
        return await proses.delete()

    value = " ".join(message.command[2:])
    rep = message.reply_to_message
    variable_l = _safe_lower(variable)
    value_l = _safe_lower(value)

    if variable_l == "set":
        if _is_on_value(value):
            stat = await ctx.db.get_var(client.me.id, "PMPERMIT")
            if stat:
                return await proses.edit(langs("pmpermit_already_on").format(client.sukses))
            await ctx.db.set_var(client.me.id, "PMPERMIT", value)
            return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
        if _is_off_value(value):
            stat = await ctx.db.get_var(client.me.id, "PMPERMIT")
            if stat:
                await ctx.db.remove_var(client.me.id, "PMPERMIT")
                return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
            return await proses.edit(langs("pmpermit_already_off").format(client.sukses))
        return await proses.edit(langs("on_off").format(client.gagal))

    if variable_l == "media":
        if value_l == "off":
            await ctx.db.remove_var(client.me.id, "PMMEDIA")
            return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
        if not rep or not rep.media:
            return await proses.edit(langs("reply_media").format(client.gagal))
        allowed_media_types = [
            MessageMediaType.PHOTO,
            MessageMediaType.VIDEO,
            MessageMediaType.ANIMATION,
            MessageMediaType.DOCUMENT,
            MessageMediaType.AUDIO,
            MessageMediaType.VOICE,
        ]
        if rep.media not in allowed_media_types:
            return await proses.edit(langs("unsupported_type").format(client.gagal))
        copy = await Tools.copy_or_download(client, message)
        sent = await client.send_message(ctx.bot.me.username, "/id PMMEDIA", reply_to_message_id=copy.id)
        await asyncio.sleep(1)
        await sent.delete()
        await copy.delete()
        file_id = ctx.state.get(client.me.id, "PMMEDIA").get("file_id")
        type = ctx.state.get(client.me.id, "PMMEDIA").get("type")
        media = {"type": type, "file_id": file_id}
        await ctx.db.set_var(client.me.id, "PMMEDIA", media)
        return await proses.edit(
            langs("pmpermit_seto").format(client.sukses, variable_l, rep.link),
            disable_web_page_preview=True,
        )

    if variable_l == "teks":
        if value_l == "reset":
            await ctx.db.remove_var(client.me.id, "PMTEXT")
            return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
        pice = client.new_arg(message) if message.reply_to_message else value
        await ctx.db.set_var(client.me.id, "PMTEXT", pice)
        return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, pice))

    if variable_l == "inline":
        if value_l in ["disable", "off"]:
            await ctx.db.set_var(client.me.id, "DISABLE_PMINLINE", True)
            return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
        await ctx.db.remove_var(client.me.id, "DISABLE_PMINLINE")
        return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))

    if variable_l == "warn":
        if value_l == "reset":
            await ctx.db.remove_var(client.me.id, "PMLIMIT")
            return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
        pice = value if not message.reply_to_message else rep.text
        if not pice.isnumeric():
            return await proses.edit(langs("give_number").format(client.gagal))
        await ctx.db.set_var(client.me.id, "PMLIMIT", pice)
        return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, pice))

    if variable_l == "disapproved":
        if value_l == "all":
            pm_ok = await ctx.db.get_list_from_var(client.me.id, "PM_OKE")
            for user in pm_ok:
                await ctx.db.remove_from_var(client.me.id, "PM_OKE", user)
            return await proses.edit(langs("pmpermit_dis_all").format(client.sukses))
        try:
            user = (await client.get_users(value)).mention
        except Exception:
            return await proses.edit(langs("valid_user").format(client.gagal))
        await ctx.db.remove_from_var(client.me.id, "PM_OKE", user)
        return await proses.edit(langs("pmpermit_disa").format(client.sukses, user))

    if variable_l == "fsub":
        if len(message.command) < 3:
            return await proses.edit(langs("pmpermit_fsub_query").format(client.gagal, message.text.split()[0]))
        if value_l == "off":
            await ctx.db.remove_var(client.me.id, "PMSUB")
            return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
        await ctx.db.set_var(client.me.id, "PMSUB", value)
        return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))

    if variable_l == "get":
        if value_l == "teks":
            txt = await ctx.db.get_var(client.me.id, "PMTEXT")
            pmtext = txt if txt else langs("pmpermit_msg")
            return await proses.edit(
                langs("pmpermit_get").format(client.sukses, value_l, pmtext),
                disable_web_page_preview=True,
                parse_mode=ParseMode.MARKDOWN,
            )
        if value_l == "fsub":
            fsub = await ctx.db.get_var(client.me.id, "PMSUB")
            return await proses.edit(langs("pmpermit_get").format(client.sukses, value_l, fsub))
        if value_l == "warn":
            lmt = await ctx.db.get_var(client.me.id, "PMLIMIT") or LIMIT
            return await proses.edit(langs("pmpermit_get").format(client.sukses, value_l, lmt))
        if value_l == "media":
            pick = await ctx.db.get_var(client.me.id, "PMMEDIA")
            return await proses.edit(langs("pmpermit_get").format(client.sukses, value_l, pick))
        if value_l == "status":
            sts = await ctx.db.get_var(client.me.id, "PMPERMIT")
            return await proses.edit(langs("pmpermit_get").format(client.sukses, value_l, sts))
        if value_l == "approved":
            pm_ok = await ctx.db.get_list_from_var(client.me.id, "PM_OKE")
            if not pm_ok:
                return await proses.edit(langs("pmpermit_approve_empty").format(client.gagal))
            msg = ""
            for count, user in enumerate(pm_ok, 1):
                try:
                    dia = await client.get_users(user)
                    full = f"<a href=tg://user?id={dia.id}>{dia.first_name} {dia.last_name or ''}</a>"
                except Exception:
                    full = user
                msg += f"{count}. {full}\n"
            return await proses.edit(msg)
        return await proses.edit(langs("give_prompt").format(client.gagal))

    if variable_l == "auto-ok":
        if value_l == "on":
            stat = await ctx.db.get_var(client.me.id, "AUTO_APPROVE")
            await ctx.db.set_var(client.me.id, "AUTO_APPROVE", value)
            return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
        if value_l == "off":
            await ctx.db.remove_var(client.me.id, "AUTO_APPROVE")
            return await proses.edit(langs("pmpermit_seto").format(client.sukses, variable_l, value))
        return await proses.edit(langs("on_off").format(client.gagal))

    return await proses.edit(langs("give_prompt").format(client.gagal))


async def okpm_cmd(client, message, langs):

    pm_ok = await ctx.db.get_list_from_var(client.me.id, "PM_OKE")
    chat_type = message.chat.type
    if chat_type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        if message.reply_to_message:
            dia = message.reply_to_message.from_user.id
        else:
            return await message.delete()
    elif chat_type == ChatType.PRIVATE:
        dia = message.chat.id
    else:
        return await message.delete()
    proses = await animate_proses(message, client.proses, langs)
    getc_pm_warns = await ctx.db.get_var(client.me.id, "PMLIMIT")
    custom_pm_warns = getc_pm_warns if getc_pm_warns else LIMIT
    if dia in pm_ok:
        return await proses.edit(langs("pmpermit_already_approve").format(client.sukses))
    try:
        async for uh in client.get_chat_history(dia, limit=int(custom_pm_warns)):
            if uh.reply_markup:
                await uh.delete()
                try:
                    del flood[str(dia)]
                    ctx.state.delete(client.me.id, dia)
                except KeyError:
                    pass
            else:
                try:
                    await client.delete_messages(dia, message_ids=flood[dia])
                    del flood[str(dia)]
                    ctx.state.delete(client.me.id, dia)
                except KeyError:
                    pass
    except Exception:
        raise
    await ctx.db.add_to_var(client.me.id, "PM_OKE", dia)
    await proses.edit(langs("pmpermit_approve").format(client.sukses))
    await asyncio.sleep(0.5)
    return await proses.delete()


async def nopm_cmd(client, message, langs):

    pm_ok = await ctx.db.get_list_from_var(client.me.id, "PM_OKE")
    proses = await animate_proses(message, client.proses, langs)
    chat_type = message.chat.type
    if chat_type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        if message.reply_to_message:
            user_id = message.reply_to_message.from_user.id
        else:
            return await message.delete()
    elif chat_type == ChatType.PRIVATE:
        user_id = message.chat.id
    else:
        return await message.delete()

    if user_id not in pm_ok:
        return await proses.edit(langs("pmpermit_already_disa").format(client.gagal))
    await ctx.db.remove_from_var(client.me.id, "PM_OKE", user_id)
    await proses.edit(langs("pmpermit_disapprove").format(client.gagal))
    await asyncio.sleep(0.5)
    return await proses.delete()


async def PMPERMIT(client, message, langs):

    gw = client.me.id
    dia = message.from_user

    pm_oke = await ctx.db.get_list_from_var(client.me.id, "PM_OKE")
    ong = await ctx.db.get_var(gw, "PMPERMIT")
    fsub = await ctx.db.get_var(gw, "PMSUB")
    if not ong:
        return
    if not fsub and dia.id in pm_oke:
        return
    if dia.is_fake or dia.is_scam:
        return await client.block_user(dia.id)
    if dia.is_support or dia.is_verified or dia.is_self or dia.is_contact:
        return
    if dia.id in SUDO_OWNERS:
        await message.reply(f"<b>Approved {dia.mention} has Owner {BOT_NAME}!!</b>", parse_mode=ParseMode.HTML)
        return await ctx.db.add_to_var(client.me.id, "PM_OKE", dia.id)

    pmtok = await ctx.db.get_var(gw, "PMTEXT")
    text_send = pmtok if pmtok else langs("pmpermit_msg")
    pm_warns = await ctx.db.get_var(gw, "PMLIMIT") or LIMIT
    async for aks in client.get_chat_history(dia.id, limit=int(pm_warns)):
        if aks.reply_markup:
            await aks.delete()
    if str(dia.id) in flood:
        flood[str(dia.id)] += 1
    else:
        flood[str(dia.id)] = 1
    if flood[str(dia.id)] > int(pm_warns):
        del flood[str(dia.id)]
        await message.reply(langs("pmpermit_blocked").format(client.sukses, client.block))
        return await client.block_user(dia.id)
    ctx.state.set(gw, dia.id, flood[str(dia.id)])
    if not await ctx.db.get_var(gw, "DISABLE_PMINLINE"):
        try:
            uniq = f"{str(uuid4())}"
            ctx.state.set(uniq.split("-")[0], f"idm_{dia.id}", id(message))
            query = f"pmpermit_inline {uniq.split('-')[0]} {dia.id}"
            return await ButtonUtils.send_inline_bot_result(message, dia.id, ctx.bot.me.username, query)
        except Exception:
            raise
    parse_text = await Tools.escape_filter(message, text_send, Tools.parse_words, target_chat_id=None)
    return await message.edit_or_reply(parse_text)


async def AUTO_APPROVE(client, message, _):
    if not await ctx.db.get_var(client.me.id, "PMPERMIT"):
        return
    if not await ctx.db.get_var(client.me.id, "AUTO_APPROVE"):
        return
    pm_ok = await ctx.db.get_list_from_var(client.me.id, "PM_OKE")
    pm_warns = await ctx.db.get_var(client.me.id, "PMLIMIT") or LIMIT
    if message.chat.id not in pm_ok:
        if message.chat.type == ChatType.BOT:
            return
        try:
            async for uh in client.get_chat_history(message.chat.id, limit=int(pm_warns)):
                if uh.reply_markup:
                    await uh.delete()
                    try:
                        del flood[str(message.chat.id)]
                        ctx.state.delete(client.me.id, message.chat.id)
                    except KeyError:
                        pass
                else:
                    try:
                        del flood[str(message.chat.id)]
                        ctx.state.delete(client.me.id, message.chat.id)
                    except KeyError:
                        pass
        except Exception:
            raise
        return await ctx.db.add_to_var(client.me.id, "PM_OKE", message.chat.id)
