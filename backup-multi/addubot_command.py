import asyncio
import traceback
from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from pyrogram import Client, errors, filters
from pyrogram.helpers import ikb, kb
from pyrogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

from src.config import (
    AKSES_DEPLOY,
    API_HASH,
    API_ID,
    BOT_ID,
    BOT_NAME,
    DEFAULT_PREFIXES,
    LOG_SELLER,
    MAX_BOT,
    SUDO_OWNERS,
    WAJIB_JOIN,
    WaktuJakarta,
    ctx,
    ubot_prefixes,
)
from src.core.clients import BaseClient
from src.helpers import ButtonUtils, HandlerRegistry, pytgcalls_registry
from src.logs import logger

from .start_command import start_home


async def setExpiredUser(user_id, bulan=None, is_trial: bool = False):
    print(f"DEBUG setExpiredUser: user_id={user_id}, bulan={bulan}, is_trial={is_trial}")
    now = datetime.now(WaktuJakarta)
    if is_trial:
        expired = now + timedelta(hours=12)
        return await ctx.db.set_expired_date(user_id, expired)
    if bulan:
        expired = now + relativedelta(months=int(bulan))
        return await ctx.db.set_expired_date(user_id, expired)
    if user_id in SUDO_OWNERS:
        expired = now + relativedelta(months=12)
        await ctx.db.set_expired_date(user_id, expired)
    else:
        expired = now + relativedelta(months=1)
        await ctx.db.set_expired_date(user_id, expired)


async def trial_userbot(client, message, langs):
    try:
        user_id = message.from_user.id
        buttons = kb(
            [
                [langs("btn_aggre")],
                [langs("btn_back")],
            ],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
        await message.reply(
            langs("policy_trial"),
            disable_web_page_preview=True,
            reply_markup=buttons,
        )
        event_aggre = await client.listen(chat_id=user_id, filters=filters.text)
        aggre_text = event_aggre.text
        if not aggre_text:
            return
        button_aggre = ButtonUtils.get_key(aggre_text)
        print(button_aggre)
        if button_aggre != "btn_aggre":
            return await start_home(client, message, langs)
        button_plan = kb(
            [
                [langs("plan_lite")],
                [langs("plan_basic"), langs("plan_pro")],
                [langs("btn_back")],
            ],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
        await message.reply(langs("chose_plan"), reply_markup=button_plan)
        event_plan = await client.listen(chat_id=user_id, filters=filters.text)
        if not event_plan.text:
            return
        choise_plan = event_plan.text
        button_choise = ButtonUtils.get_key(choise_plan)
        if button_choise not in ["plan_lite", "plan_basic", "plan_pro"]:
            return await start_home(client, message, langs)

        plan = choise_plan.split()[2]
        print(plan)
        if await ctx.db.get_var(user_id, f"TRIAL {plan}"):
            buttons = ButtonUtils.start_menu(user_id, langs)
            return await message.reply(
                ">**Maaf, klaim trial userbot hanya bisa dilakukan sekali seumur hidup. Sisa nya beli boss.**",
                reply_markup=buttons,
            )
        if plan == "Pro":
            setplan = "is_pro"
        else:
            setplan = plan.lower()
        await ctx.db.set_var(user_id, f"TRIAL {plan}", True)
        await ctx.db.set_var(user_id, "plan", setplan)
        return await create_userbots(client, message, langs, is_trial=True)
    except Exception as er:
        logger.error(traceback.format_exc())
        return await message.reply(langs("error").format(client.gagal, str(er)))


async def mari_buat_userbot(client, message, langs):
    user_id = message.from_user.id
    if ctx.session.get_count() == MAX_BOT:
        return await message.reply(langs("max_create_ubot").format(ctx.session.get_count()))
    get_exp_user = await ctx.db.get_expired_date(user_id)
    now = datetime.now(WaktuJakarta)
    if get_exp_user and now >= get_exp_user:
        await message.reply(
            langs("cant_create_user_expired").format(get_exp_user.astimezone(WaktuJakarta).strftime("%Y-%m-%d %H:%M")),
            reply_markup=ikb([[(langs("btn_back"), "starthome")]]),
        )
        return await ctx.db.rem_expired_date(user_id)
    if not get_exp_user and user_id not in AKSES_DEPLOY:
        buttons = ikb(
            [
                [(langs("btn_aggre"), "go_payment")],
                [(langs("btn_back"), "starthome"), (langs("btn_close"), "buttonclose")],
            ]
        )
        text = f"<blockquote expandable>{langs('policy_message').format(BOT_NAME)}</blockquote>"
        return await message.reply(
            text,
            disable_web_page_preview=True,
            reply_markup=buttons,
        )
    else:
        return await create_userbots(client, message, langs)


async def create_userbots(client, message, langs, is_trial: bool = False):
    from pytgcalls import PyTgCalls

    try:
        user_id = message.from_user.id
        anu = ReplyKeyboardMarkup(
            [
                [KeyboardButton(text=langs("btn_my_phone"), request_contact=True)],
            ],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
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
        while True:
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
                break
            except errors.exceptions.bad_request_400.PhoneCodeInvalid:
                await client.send_message(user_id, langs("wrong_otp"))
                continue
            except errors.exceptions.bad_request_400.PhoneCodeExpired:
                return await client.send_message(user_id, langs("expired_otp"))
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
                except Exception:
                    await client.send_message(
                        user_id,
                        langs("wrong_v2l"),
                    )
                    continue
            break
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
            in_memory=True,
            plugins={"root": "src.modules"},
        )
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
        if not await ctx.db.get_expired_date(kn_client.me.id):
            await setExpiredUser(kn_client.me.id, is_trial=is_trial)
        await ctx.db.add_ubot(
            user_id=int(kn_client.me.id),
            session_string=session_string,
        )
        if not user_id == kn_client.me.id:
            ctx.session.remove_session(kn_client.me.id)
            await ctx.db.remove_ubot(kn_client.me.id)
            await kn_client.log_out()
            return await bot_msg.edit(langs("using_yourself"))
        if is_trial:
            user_token = "- (Trial tidak mendapatkan token)"
        else:
            user_token = await ctx.db.generate_token(kn_client.me.id)
        await asyncio.sleep(1)
        seles = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
        if kn_client.me.id not in seles:
            try:
                AKSES_DEPLOY.remove(kn_client.me.id)
            except Exception:
                pass
        for chat in WAJIB_JOIN:
            try:
                await kn_client.join_chat(chat)
            except Exception:
                pass
        keyb = ButtonUtils.start_menu(user_id, langs)
        exp = await ctx.db.get_expired_date(kn_client.me.id)
        PLAN = "basic" if await ctx.db.get_var(kn_client.me.id, "plan") == "basic" else "pro"
        expir = exp.astimezone(WaktuJakarta).strftime("%Y-%m-%d %H:%M")
        text_done = langs("userbot_activate").format(
            client.me.mention,
            kn_client.me.id,
            kn_client.me.first_name,
            kn_client.me.last_name or "",
            kn_client.me.id,
            PLAN,
            " ".join(prefix),
            user_token,
            expir,
        )
        await bot_msg.edit(text_done, disable_web_page_preview=True, reply_markup=keyb)
        return await client.send_message(
            LOG_SELLER,
            f"""
<b>❏ Notifikasi Userbot Aktif</b>
<b>├ Akun :</b> <a href=tg://user?id={kn_client.me.id}>{kn_client.me.first_name} {kn_client.me.last_name or ''}</a> 
<b>├ ID :</b> <code>{kn_client.me.id}</code>
<b>╰ User Token :</b> <code>{user_token}</code>""",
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
