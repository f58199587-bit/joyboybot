import asyncio
from datetime import datetime, timedelta

from pyrogram import Client, errors, filters
from pyrogram.errors import ListenerTimeout
from pyrogram.helpers import ikb, kb
from pyrogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

from src.config import (
    API_HASH,
    API_ID,
    BOT_NAME,
    DEFAULT_PREFIXES,
    LOG_SELLER,
    WAJIB_JOIN,
    WaktuJakarta,
    ctx,
    ubot_prefixes,
)
from src.core.clients import BaseClient
from src.helpers import (
    ButtonUtils,
    HandlerRegistry,
    Tools,
    pytgcalls_registry,
    stoped_ubot,
)
from src.logs import logger


async def token_cmd(client, message, langs):
    msg = langs("token_information")

    buttons = ikb(
        [
            [(langs("btn_use_token"), "use_token"), (langs("btn_revoke_token"), "revoke_token")],
            [(langs("btn_back"), "starthome")],
        ]
    )
    return await message.reply(msg, reply_markup=buttons)


async def migrate_data(olduser: int, newuser: int):
    plan = await ctx.db.get_var(olduser, "plan")
    if plan:
        await ctx.db.set_var(newuser, "plan", plan)
    prefix = await ctx.db.get_pref(olduser)
    if prefix:
        await ctx.db.set_pref(newuser, prefix)
    cek_log = await ctx.db.get_var(olduser, "GRUPLOG")
    if cek_log:
        await ctx.db.remove_var(olduser, "GRUPLOG")
    all_var = await ctx.db.all_var(olduser)
    if all_var:
        for key, value in all_var.items():
            await ctx.db.set_var(newuser, key, value, query="vars")

    all_notes = await ctx.db.all_var(olduser, query="notes")
    if all_notes:
        for key, value in all_notes.items():
            await ctx.db.set_var(newuser, key, value, query="notes")

    return True


async def tools_token(client, query, langs):
    from pytgcalls import PyTgCalls

    data = query.data
    user_id = query.from_user.id
    if data == "use_token":
        await query.message.delete()
        try:
            token_ask = await client.ask(
                user_id,
                langs("token_ask"),
                filters=filters.text,
                timeout=90,
            )
            if token_ask.text.startswith("/"):
                return await client.send_message(user_id, langs("canceled_proses"))
        except ListenerTimeout:
            return await client.send_message(user_id, langs("canceled_proses"))
        token = token_ask.text
        status = await ctx.db.check_token_usage(str(token))
        if status["valid"] is False:
            return await client.send_message(user_id, langs("token_input_invalid"))
        mention = (await client.get_users(int(status["owner"]))).mention
        tanggal = status["created_at"]
        oldowner = status["owner"]
        PLAN = await ctx.db.get_var(int(oldowner), "plan")
        history = ""
        for count, story in enumerate(status["usage_history"], 1):
            history += f"{count}.{Tools.jakartaTime(story['timestamp'])} | {story['description']}\n"
        msg = langs("token_data_info").format(
            mention,
            token,
            PLAN,
            status["usage_count"],
            status["max_usage"],
            status["remaining_usage"],
            history,
            Tools.jakartaTime(tanggal),
        )
        mention0 = (await client.get_users(user_id)).mention
        try:
            await client.send_message(
                int(oldowner),
                langs("token_send_oldowner").format(mention0),
            )
        except Exception:
            pass
        try:
            buttons = kb(
                [[(langs("btn_yes")), (langs("btn_no"))]],
                resize_keyboard=True,
                one_time_keyboard=True,
            )
            waiting = await client.ask(user_id, msg, filters=filters.text, timeout=300, reply_markup=buttons)
        except ListenerTimeout:
            return await client.send_message(user_id, langs("canceled_proses"))
        button_key = ButtonUtils.get_key(waiting.text)
        if waiting.text.startswith("/") or button_key == "btn_no":
            return await client.send_message(
                user_id,
                langs("canceled_proses"),
                reply_markup=ReplyKeyboardRemove(),
            )
        anu = ReplyKeyboardMarkup(
            [
                [KeyboardButton(text=langs("btn_my_phone"), request_contact=True)],
            ],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
        try:
            try:
                phone = await client.ask(
                    user_id,
                    langs("phone_ask"),
                    reply_markup=anu,
                )
                phone_number = phone.contact.phone_number
            except AttributeError:
                try:
                    phone = await client.ask(
                        user_id,
                        langs("phone_ask"),
                        reply_markup=anu,
                    )
                    phone_number = phone.contact.phone_number
                except Exception as err:
                    return await client.send_message(
                        user_id,
                        langs("error").format(client.gagal, str(err)),
                        reply_markup=ButtonUtils.start_menu(user_id, langs),
                    )
            new_client = Client(
                name=str(user_id),
                api_id=API_ID,
                api_hash=API_HASH,
                in_memory=True,
            )
            await asyncio.sleep(2)
            get_otp = await client.send_message(
                user_id,
                langs("sending_otp"),
                reply_markup=ReplyKeyboardRemove(),
            )
            await new_client.connect()
            try:
                code = await new_client.send_code(phone_number.strip())
            except errors.exceptions.bad_request_400.ApiIdInvalid as AID:
                await get_otp.delete()
                return await client.send_message(user_id, AID)
            except errors.exceptions.bad_request_400.PhoneNumberInvalid as PNI:
                await get_otp.delete()
                return await client.send_message(user_id, PNI)
            except errors.exceptions.bad_request_400.PhoneNumberFlood as PNF:
                await get_otp.delete()
                return await client.send_message(user_id, PNF)
            except errors.exceptions.bad_request_400.PhoneNumberBanned as PNB:
                await get_otp.delete()
                return await client.send_message(user_id, PNB)
            except errors.exceptions.bad_request_400.PhoneNumberUnoccupied as PNU:
                await get_otp.delete()
                return await client.send_message(user_id, PNU)
            except Exception as error:
                await get_otp.delete()
                return await client.send_message(
                    user_id,
                    langs("error").format(client.gagal, str(error)),
                    reply_markup=ButtonUtils.start_menu(user_id, langs),
                )
            await get_otp.delete()
            otp = await client.ask(user_id, langs("check_otp"))
            if otp.text.startswith("/"):
                return await client.send_message(
                    user_id,
                    langs("canceled_proses"),
                    reply_markup=ButtonUtils.start_menu(user_id, langs),
                )
            otp_code = otp.text
            try:
                await new_client.sign_in(
                    phone_number.strip(),
                    code.phone_code_hash,
                    phone_code=" ".join(str(otp_code)),
                )
            except errors.exceptions.bad_request_400.PhoneCodeInvalid as PCI:
                return await client.send_message(user_id, PCI)
            except errors.exceptions.bad_request_400.PhoneCodeExpired as PCE:
                return await client.send_message(user_id, PCE)
            except errors.exceptions.bad_request_400.BadRequest as error:
                return await client.send_message(
                    user_id,
                    langs("error").format(client.gagal, str(error)),
                    reply_markup=ButtonUtils.start_menu(user_id, langs),
                )
            except errors.exceptions.unauthorized_401.SessionPasswordNeeded:
                two_step_code = await client.ask(user_id, langs("input_2step"))
                if two_step_code.text.startswith("/"):
                    return await client.send_message(
                        user_id,
                        langs("canceled_proses"),
                        reply_markup=ButtonUtils.start_menu(user_id, langs),
                    )
                new_code = two_step_code.text
                try:
                    await new_client.check_password(new_code)
                except Exception as error:
                    return await client.send_message(
                        user_id,
                        langs("error").format(client.gagal, str(error)),
                        reply_markup=ButtonUtils.start_menu(user_id, langs),
                    )
            session_string = await new_client.export_session_string()
            await new_client.disconnect()
            new_client.storage.session_string = session_string
            new_client.in_memory = False
            bot_msg = await client.send_message(
                user_id,
                langs("proses_msg").format(client.proses),
                disable_web_page_preview=True,
            )
            await asyncio.sleep(2)
            kn_client = BaseClient(
                name=str(user_id),
                api_id=API_ID,
                api_hash=API_HASH,
                session_string=session_string,
                device_model=BOT_NAME,
                system_version="Arch Linux",
                app_version="v15.03.23",
                plugins={"root": "src.modules"},
            )
            expired_dt = await ctx.db.get_expired_date(int(oldowner))
            now1 = datetime.now(expired_dt.tzinfo)
            total_days = (expired_dt - now1).days
            new_expired_date = datetime.now(expired_dt.tzinfo) + timedelta(days=total_days)
            await ctx.db.set_expired_date(user_id, new_expired_date)
            try:
                await kn_client.start()
                ctx.session.add_session(kn_client.me.id, kn_client)
                kn_client.group_call = PyTgCalls(kn_client)
                pytgcalls_registry.apply_handlers(kn_client.group_call)
                HandlerRegistry.attach_handlers(kn_client)

                prefix = await ctx.db.get_pref(kn_client.me.id)
                if not prefix:
                    prefix = DEFAULT_PREFIXES
                ubot_prefixes[kn_client.me.id] = prefix

            except Exception as e:
                logger.error(f"Error Client: {str(e)}")
            await ctx.db.add_ubot(
                user_id=int(kn_client.me.id),
                session_string=session_string,
            )
            if not user_id == kn_client.me.id:
                ctx.session.remove_session(kn_client.me.id)
                await ctx.db.remove_ubot(kn_client.me.id)
                await kn_client.log_out()
                return await bot_msg.edit(langs("using_yourself"))
            await migrate_data(int(oldowner), kn_client.me.id)
            await stoped_ubot(int(oldowner))
            new_token = await ctx.db.generate_token(str(kn_client.me.id))
            await ctx.db.use_token(new_token)
            await asyncio.sleep(1)
            for chat in WAJIB_JOIN:
                try:
                    await kn_client.join_chat(chat)
                except Exception:
                    pass
            prefix = DEFAULT_PREFIXES
            keyb = ButtonUtils.start_menu(user_id, langs)
            exp = await ctx.db.get_expired_date(kn_client.me.id)
            expir = exp.astimezone(WaktuJakarta).strftime("%Y-%m-%d %H:%M")
            text_done = langs("userbot_activate").format(
                client.me.mention,
                kn_client.me.id,
                kn_client.me.first_name,
                kn_client.me.last_name or "",
                kn_client.me.id,
                PLAN,
                " ".join(prefix),
                new_token,
                expir,
            )
            await bot_msg.edit(text_done, disable_web_page_preview=True, reply_markup=keyb)
            return await client.send_message(
                LOG_SELLER,
                f"""
<b>❏ Notifikasi Claim Token</b>
<b>├ Token dari:</b> `{int(oldowner)}`
<b>├ Akun :</b> <a href=tg://user?id={kn_client.me.id}>{kn_client.me.first_name} {kn_client.me.last_name or ''}</a> 
<b>├ ID :</b> <code>{kn_client.me.id}</code>
<b>╰ User Token :</b> <code>{new_token}</code>
""",
                reply_markup=ikb(
                    [
                        [
                            (
                                "Cek Kadaluarsa",
                                f"cek_masa_aktif {kn_client.me.id}",
                                "callback_data",
                            )
                        ]
                    ]
                ),
                disable_web_page_preview=True,
            )
        except Exception:
            raise
    elif data == "revoke_token":
        buttons = ikb([[(langs("btn_back"), "starthome")], [(langs("btn_close"), "buttonclose")]])
        if user_id not in ctx.session.get_list():
            return await query.edit_message_text(
                langs("dont_have_token"),
                reply_markup=buttons,
            )
        revoked, txt = await ctx.db.revoke_token(user_id)
        if revoked:
            return await query.edit_message_text(txt, reply_markup=buttons)
        return await query.edit_message_text(txt, reply_markup=buttons)
