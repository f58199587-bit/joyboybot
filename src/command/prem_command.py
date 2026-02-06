import asyncio
from datetime import datetime, timedelta

from pyrogram import raw
from pyrogram.errors import (
    ChannelInvalid,
    FloodWait,
    InputUserDeactivated,
    PeerIdInvalid,
    UserIsBlocked,
    UsernameNotOccupied,
)
from pyrogram.helpers import kb

from src.config import (
    AKSES_DEPLOY,
    BOT_ID,
    IS_JASA_PRIVATE,
    KYNAN,
    LOG_SELLER,
    SUDO_OWNERS,
    WaktuJakarta,
    ctx,
)

from .addubot_command import setExpiredUser


async def sewa_expired(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in KYNAN:
        return
    if len(message.command) < 2:
        return await message.edit_or_reply(">**Gunakan perintah: /sewa total-hari**")
    get_day = int(message.command[1])
    now = datetime.now(WaktuJakarta)
    expire_date = now + timedelta(days=int(get_day))
    await ctx.db.set_expired_date(client.me.id, expire_date)
    return await message.edit_or_reply(f"{client.me.id} telah diaktifkan selama {get_day} hari.")


async def set_plan(client, message, langs):
    user = message.from_user.id
    reseller = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
    if user not in reseller:
        return await message.edit_or_reply("<b>Kamu bukan reseller!!</b>")
    user_id, plan = await client.extract_user_and_reason(message)
    if not user_id:
        return await message.edit_or_reply(langs("setplan_valid").format(client.gagal, message.text.split()[0]))
    try:
        get_id = (await client.get_users(user_id)).id
    except Exception as error:
        return await message.edit_or_reply(str(error))
    bef_plan = await ctx.db.get_var(user_id, "plan")
    if not plan:
        return await message.edit_or_reply(langs("setplan_validplan").format(client.gagal))
    if plan not in ["lite", "basic", "is_pro"]:
        return await message.edit_or_reply(langs("setplan_validplan").format(client.gagal))
    await ctx.db.set_var(user_id, "plan", plan)
    return await message.edit_or_reply(langs("setplan_sukses").format(client.sukses, get_id, bef_plan, plan))


async def add_prem_user(client, message, langs):
    cmd_plan = message.command[0]
    if cmd_plan == "pro":
        user_plan = "is_pro"
    elif cmd_plan == "addprem":
        if not IS_JASA_PRIVATE:
            return
        user_plan = "is_pro"
    else:
        user_plan = cmd_plan
    user = message.from_user
    reseller = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
    if user.id not in reseller:
        return await message.edit_or_reply(langs("only_seller").format(client.gagal))
    user_id, get_bulan = await client.extract_user_and_reason(message)
    if not user_id:
        return await message.edit_or_reply(langs("give_akses_valid").format(client.gagal, message.text.split()[0]))
    try:
        get_id = (await client.get_users(user_id)).id
    except Exception as error:
        return await message.edit_or_reply(str(error))
    if not get_bulan:
        get_bulan = 1
    premium = AKSES_DEPLOY
    if get_id in premium:
        return await message.edit_or_reply(langs("akses_already_have").format(client.gagal, get_id))
    AKSES_DEPLOY.append(get_id)
    if not await ctx.db.get_expired_date(get_id):
        print(get_bulan)
        await setExpiredUser(get_id, get_bulan)
    await message.edit_or_reply(langs("akses_sukses").format(client.sukses, user_plan, get_id, ctx.bot.me.username))
    target1 = f"<a href=tg://user?id={message.from_user.id}>{message.from_user.first_name} {message.from_user.last_name or ''}</a>"
    try:
        target = await ctx.bot.get_users(user_id)
        target2 = f"<a href=tg://user?id={target.id}>{target.first_name} {target.last_name or ''}</a>"
    except Exception:
        target2 = get_id
    await ctx.bot.send_message(
        LOG_SELLER,
        f"<b>User: {target1} gives access to: {target2}, plan {user_plan}</b>",
    )
    await ctx.db.set_var(get_id, "plan", user_plan)
    try:
        return await ctx.bot.send_message(
            get_id,
            "Selamat ! Akun anda sudah memiliki akses untuk pembuatan Userbot",
            reply_markup=kb(
                [[langs("lanjut_buat_userbot")]],
                resize_keyboard=True,
                one_time_keyboard=True,
            ),
        )
    except Exception:
        pass


async def un_prem_user(client, message, langs):
    user = message.from_user
    reseller = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
    if user.id not in reseller:
        return await message.edit_or_reply(langs("only_seller").format(client.gagal))
    user_id = await client.extract_user(message)
    if not user_id:
        return await message.edit_or_reply(langs("valid_user").format(client.gagal))
    try:
        user = await client.get_users(user_id)
    except Exception as error:
        await message.edit_or_reply(str(error))
    delpremium = AKSES_DEPLOY
    if user.id not in delpremium:
        return await message.edit_or_reply(langs("akses_none").format(client.gagal))
    AKSES_DEPLOY.remove(user.id)
    await ctx.db.rem_expired_date(user.id)
    await ctx.db.remove_var(user.id, "plan")
    return await message.edit_or_reply(langs("unprem_sukses").format(client.sukses, user.mention))


async def add_seller(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in SUDO_OWNERS:
        return
    user = None
    user_id = await client.extract_user(message)
    if not user_id:
        return await message.edit_or_reply("Balas pesan pengguna atau berikan user_id/username")
    try:
        user = await client.get_users(user_id)
    except Exception as error:
        await message.edit_or_reply(str(error))
    seles = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
    if user.id in seles:
        return await message.edit_or_reply("Sudah menjadi reseller.")

    await ctx.db.add_to_var(BOT_ID, "SELLER", user.id)
    return await message.edit_or_reply(f"✅ {user.mention} telah menjadi reseller")


async def un_seller(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in SUDO_OWNERS:
        return
    user = None
    user_id = await client.extract_user(message)
    if not user_id:
        return await message.edit_or_reply("Balas pesan pengguna atau berikan user_id/username")
    try:
        user = await client.get_users(user_id)
    except Exception as error:
        await message.edit_or_reply(str(error))
    seles = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
    if user.id not in seles:
        return await message.edit_or_reply("Tidak ditemukan")
    await ctx.db.remove_from_var(BOT_ID, "SELLER", user.id)
    return await message.edit_or_reply(f"{user.mention} berhasil dihapus")


async def send_broadcast(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in SUDO_OWNERS:
        return
    users = await ctx.db.get_list_from_var(client.me.id, "BROADCAST")
    if not message.reply_to_message:
        return await message.edit_or_reply("<b>Silahkan balas ke pesan!</b>")
    gagal = 0
    sukses = 0
    x = message.reply_to_message.id
    y = message.chat.id
    for i in users:
        try:
            (await client.forward_messages(i, y, x) if message.reply_to_message else await client.send_message(i, y, x))
            sukses += 1
        except FloodWait as e:
            await asyncio.sleep(e.value)
            (await client.forward_messages(i, y, x) if message.reply_to_message else await client.send_message(i, y, x))
            sukses += 1
        except UserIsBlocked:
            await ctx.db.remove_from_var(BOT_ID, "BROADCAST", i)
            gagal += 1
            continue
        except PeerIdInvalid:
            await ctx.db.remove_from_var(BOT_ID, "BROADCAST", i)
            gagal += 1
            continue
        except InputUserDeactivated:
            await ctx.db.remove_from_var(BOT_ID, "BROADCAST", i)
            gagal += 1
            continue
    return await message.edit_or_reply(
        f"<b>Berhasil mengirim pesan ke `{sukses}` pengguna, gagal ke `{gagal}` pengguna, dari `{len(users)}` pengguna.</b>",
    )


async def mass_report(client, message, langs):
    devs = message.from_user if message.from_user else message.sender_chat
    if devs.id not in SUDO_OWNERS:
        return
    if len(message.command) < 2:
        await message.edit_or_reply(
            "Please provide a channel username.\nUsage: `massreport [user|channel] username`",
        )
        return
    command, uname = client.extract_type_and_msg(message)
    if command == "channel":
        report_text = (
            "This channel spreads fake news, misleads people, thereby inciting aggression "
            "and calling for war between nations. It contains posts with violent threats to the life "
            "and health of Ukrainian citizens. Under international law, this is regarded as terrorism. "
            "Therefore we ask You to block it as soon as possible!"
        )
        status_msg = await message.edit_or_reply(f"⏳ Reporting {uname}...")
        try:
            for user_id in ctx.session.get_list():
                user = ctx.session.get_session(user_id)
                if user:
                    try:
                        peer = await user.resolve_peer(uname)
                    except UsernameNotOccupied:
                        await message.edit_or_reply(f"❌ Username {uname} does not exist.")
                        return
                    except ChannelInvalid:
                        await message.edit_or_reply(
                            f"❌ Channel @{uname} is invalid or not accessible.",
                        )
                        return
                    except PeerIdInvalid:
                        await message.edit_or_reply(f"❌ Cannot find entity {uname}.")
                        return
                    await user.invoke(
                        raw.functions.account.ReportPeer(
                            peer=peer,
                            reason=raw.types.InputReportReasonOther(),
                            message=report_text,
                        )
                    )

            return await status_msg.edit(f"✅ {uname} has been reported successfully.")

        except Exception:
            import traceback

            error_traceback = traceback.format_exc()
            return await status_msg.reply(f"❌ Error occurred while reporting:\n`{error_traceback}`")
    elif command == "user":
        try:
            status_msg = await message.edit_or_reply(f"⏳ Processing report for user {uname}...")
            report_text = (
                "This user spreads fake news, misleads people, thereby inciting aggression "
                "and calling for war between nations. The account contains violent threats "
                "and promotes harmful content. Under platform guidelines, this account "
                "should be suspended. Please review and take appropriate action."
            )
            for user_id in ctx.session.get_list():
                user = ctx.session.get_session(user_id)
                if user:
                    try:
                        peer = await user.resolve_peer(uname)
                    except UsernameNotOccupied:
                        await status_msg.edit(f"❌ Username {uname} does not exist.")
                        return
                    except PeerIdInvalid:
                        await status_msg.edit(f"❌ Cannot find user {uname}.")
                        return
                    await user.invoke(
                        raw.functions.account.ReportPeer(
                            peer=peer,
                            reason=raw.types.InputReportReasonOther(),
                            message=report_text,
                        )
                    )
            return await status_msg.edit(f"✅ User @{uname} has been reported successfully.")

        except Exception:
            import traceback

            error_traceback = traceback.format_exc()
            return await status_msg.edit(f"❌ Error occurred while reporting user:\n`{error_traceback}`")


async def get_seles_user(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in SUDO_OWNERS:
        return
    text = ""
    count = 0
    seles = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
    for user_id in seles:
        try:
            user = await client.get_users(user_id)
            count += 1
            userlist = f"• {count}: <a href=tg://user?id={user.id}>{user.first_name} {user.last_name or ''}</a> > <code>{user.id}</code>"
        except Exception:
            continue
        text += f"{userlist}\n"
    if not text:
        return await message.reply_text("Tidak ada pengguna yang ditemukan")
    else:
        return await message.reply_text(text)


async def addexpired_user(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in SUDO_OWNERS:
        return
    user_id, get_day = await client.extract_user_and_reason(message)
    if not user_id:
        return await message.edit_or_reply(f"{message.text.split()[0]} user_id/username - hari")
    try:
        get_id = (await client.get_users(user_id)).id
    except Exception as error:
        return await message.edit_or_reply(str(error))
    if not get_day:
        get_day = 30
    now = datetime.now(WaktuJakarta)
    expire_date = now + timedelta(days=int(get_day))
    await ctx.db.set_expired_date(user_id, expire_date)
    return await message.edit_or_reply(f"{get_id} telah diaktifkan selama {get_day} hari.")


async def cek_expired(client, message, langs):
    user_id = await client.extract_user(message)
    if not user_id:
        return await message.edit_or_reply("Pengguna tidak ditemukan")
    expired_date = await ctx.db.get_expired_date(user_id)
    if not expired_date:
        return await message.edit_or_reply(f"{user_id} belum diaktifkan.")
    expir = expired_date.astimezone(WaktuJakarta).strftime("%Y-%m-%d %H:%M")
    return await message.edit_or_reply(f"{user_id} aktif hingga {expir}.")


async def unexpired(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in SUDO_OWNERS:
        return
    user = None
    user_id = await client.extract_user(message)
    if not user_id:
        return await message.edit_or_reply("User tidak ditemukan")
    try:
        user = await client.get_users(user_id)
    except Exception as error:
        return await message.edit_or_reply(str(error))
    await ctx.db.rem_expired_date(user.id)
    return await message.edit_or_reply(f"✅ {user.id} expired telah dihapus")


async def get_prem_user(client, message, langs):
    user = message.from_user if message.from_user else message.sender_chat
    if user.id not in SUDO_OWNERS:
        return
    text = ""
    count = 0
    for user_id in AKSES_DEPLOY:
        try:
            user = await client.get_users(user_id)
            count += 1
            userlist = f"• {count}: <a href=tg://user?id={user.id}>{user.first_name} {user.last_name or ''}</a> > <code>{user.id}</code>"
        except Exception:
            continue
        text += f"{userlist}\n"
    if not text:
        return await message.reply_text("Tidak ada pengguna yang ditemukan")
    else:
        return await message.reply_text(text)


async def seller_cmd(client, message, langs):
    reseller = await ctx.db.get_list_from_var(BOT_ID, "SELLER")
    if not reseller:
        return await message.edit_or_reply("<b>Kamu belum memiliki reseller!!</b>")
    msg = ""
    for count, usr in enumerate(reseller, 1):
        try:
            data = await ctx.db.get_var(usr, "penjualan") or 0
            mention = (await ctx.bot.get_users(int(usr))).mention
        except Exception:
            continue
        msg += f"{count}.<b>{mention} | penjualan bulan ini</b> {data}\n"
    return await message.edit_or_reply(msg)
