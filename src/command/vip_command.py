import asyncio
import traceback
from datetime import datetime, timedelta
from uuid import uuid4

from pyrogram.enums import ChatMemberStatus
from pyrogram.helpers import ikb
from pyrogram.types import InlineQueryResultCachedPhoto

from src.config import LOG_BACKUP, WaktuJakarta, ctx
from src.helpers import (
    ButtonUtils,
    MessageHelpers,
    SaweriaScraper,
    animate_proses,
)
from src.logs import logger

from .payment_command import transactions


async def getvip_cmd(client, message, langs):
    saweria_user = await ctx.db.get_var(client.me.id, "SAWERIA_ACCOUNT")
    proses = await animate_proses(message, client.proses, langs)
    if not saweria_user:
        return await proses.edit(langs("saweria_need_login").format(client.gagal, message.text.split()[0]))
    if len(message.command) < 3:
        return await proses.edit(langs("vip_valid").format(client.gagal, message.text.split()[0]))
    part_data = message.text.split()
    chat_ids_str = part_data[1]
    harga = int(part_data[2])
    chat_ids = [cid.strip() for cid in chat_ids_str.split(",")]
    chat_ids_int = []
    for chat_id in chat_ids:
        try:
            chat_ids_int.append(int(chat_id))
        except Exception:
            return await proses.edit(langs("error").format(client.gagal))
    channel_info_list = []
    invalid_channels = []
    for chat_id in chat_ids_int:
        try:
            chat_info = await client.get_chat(chat_id)
            channel_info_list.append({"id": chat_id, "title": chat_info.title})
        except Exception:
            invalid_channels.append(str(chat_id))

    if invalid_channels:
        return await proses.edit(langs("vip_ch_notvalid").format(client.gagal, ", ".join(invalid_channels)))

    if not channel_info_list:
        return await proses.edit(langs("vip_not_validall").format(client.gagal))
    if harga < 1000:
        return await proses.edit(f"{client.gagal}**Minimal harga 1000 TOLOL**")
    data_inline = {"vip_chat": channel_info_list, "harga": harga, "client_id": client.me.id, "user_id": message.chat.id}
    uniq = f"{str(uuid4())}"
    ctx.state.set(uniq.split("-")[0], uniq.split("-")[0], data_inline)
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_vip {uniq.split('-')[0]}",
        )
        if inline:
            return await proses.delete()
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def cekmem_vipcmd(client, message, langs):
    proses = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        return await proses.edit(langs("vip_cekmem_valid").format(client.gagal, message.text.split()[0]))

    target_user = None
    target_chat_id = None

    if message.reply_to_message:
        if len(message.command) == 2:
            target_user = message.reply_to_message.from_user
            try:
                target_chat_id = int(message.text.split()[1])
            except Exception as er:
                return await proses.edit(langs("error").format(client.gagal, str(er)))
        else:
            return await proses.edit(langs("vip_cekmem_valid").format(client.gagal, message.text.split()[0]))
    else:
        if len(message.command) == 3:
            user_input = message.text.split()[1]
            chat_input = message.text.split()[2]

            try:
                target_chat_id = int(chat_input)
            except Exception as er:
                return await proses.edit(langs("error").format(client.gagal, str(er)))

            try:
                target_user = await client.get_users(user_input)
            except Exception:
                return await proses.edit(langs("need_meet").format(client.gagal))
        else:
            return await proses.edit(langs("vip_cekmem_valid").format(client.gagal, message.text.split()[0]))

    if not target_user or not target_chat_id:
        return await proses.edit(langs("need_meet").format(client.gagal))

    try:
        vip_members = await ctx.db.get_list_from_var(client.me.id, f"channelvip_{target_chat_id}")
        user_is_vip = target_user.id in vip_members
        try:
            chat_member = await client.get_chat_member(target_chat_id, target_user.id)
            user_in_channel = chat_member.status == ChatMemberStatus.MEMBER

            try:
                chat_info = await client.get_chat(target_chat_id)
                chat_title = chat_info.title
            except Exception as er:
                return await proses.edit(langs("error").format(client.gagal, str(er)))

            if user_is_vip and user_in_channel:
                return await proses.edit(
                    langs("uservip_ischannel").format(client.sukses, target_user.mention, chat_title)
                )

            elif user_is_vip and not user_in_channel:
                try:
                    invite_link = await client.create_chat_invite_link(
                        target_chat_id,
                        member_limit=1,
                    )

                    await proses.edit(
                        langs("vipmem_getlink").format(
                            client.sukses,
                            target_user.mention,
                            chat_title,
                            client.klip,
                            invite_link.invite_link,
                            client.msg,
                        )
                    )

                except Exception as e:
                    return await proses.edit(langs("error").format(client.gagal, str(e)))

            else:
                return await proses.edit(langs("vipmem_notmem").format(client.gagal, target_user.mention, chat_title))

        except Exception as e:
            return await proses.edit(langs("error").format(client.gagal, str(e)))

    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def inlinevip_result(answer, inline_query, langs):
    saweria_manager = SaweriaScraper()
    _, uniq = inline_query.query.split()

    data_pay = ctx.state.get(uniq, uniq)
    if not data_pay:
        raise

    client_id = int(data_pay["client_id"])
    harga = int(data_pay["harga"])
    channel_list = data_pay["vip_chat"]
    user_id = int(data_pay["user_id"])

    data_client = await ctx.db.get_var(client_id, "SAWERIA_ACCOUNT")
    if not data_client:
        raise

    saweria_email = data_client["saweria_email"]
    saweria_userid = data_client["saweria_userid"]

    if len(channel_list) == 1:
        nama_paket = channel_list[0].get("title")
        item_name = nama_paket
    else:
        nama_paket = "Multi VIP"
        item_name = f"Paket VIP: {len(channel_list)} Channel"

    userbot = ctx.session.get_session(client_id)
    if not userbot:
        raise

    qr_string, trx_id, qr_stream = await saweria_manager.create_payment(
        user_id=saweria_userid,
        amount=harga,
        name=userbot.me.first_name,
        email=saweria_email,
        message=item_name,
        creator_name=userbot.me.first_name,
    )

    if not qr_stream:
        raise

    now = datetime.now(WaktuJakarta)
    hasil_expired = now + timedelta(minutes=3)
    amount_raw = saweria_manager.get_amount(qr_string)

    text = langs("inline_vip")["msg_pay"].format(MessageHelpers.format_rupiah(amount_raw), item_name)

    for idx, channel in enumerate(channel_list, 1):
        text += f"  {idx}. {channel['title']}\n"

    text += langs("inline_vip")["msg_detail"].format(
        trx_id, now.strftime("%d/%m/%Y %H:%M"), hasil_expired.strftime("%H:%M"), hasil_expired.strftime("%d/%m/%Y")
    )
    data_pay["trx_id"] = trx_id
    image_qris = await ctx.bot.send_photo(LOG_BACKUP, qr_stream)
    buttons = ikb([[(langs("btn_no"), f"btlvip {uniq}")]])
    answer.append(
        InlineQueryResultCachedPhoto(photo_file_id=image_qris.photo.file_id, caption=text, reply_markup=buttons)
    )

    transactions[trx_id] = {
        "expire_time": hasil_expired,
        "done": False,
        "item_name": item_name,
        "amount": amount_raw,
        "trx_id": trx_id,
        "channel_list": channel_list,
        "client_id": client_id,
        "user_id": user_id,
        "userbot": userbot,
        "uniq": uniq,
    }

    await ctx.task_manager.create_task(monitor_payment(trx_id, langs, image_qris), name=f"payment_{trx_id}")

    return answer


async def btlvip_cmd(client, callback, langs):
    _, uniq = callback.data.split()
    data_pay = ctx.state.get(uniq, uniq)
    if not data_pay:
        return await callback.answer(langs("cbdata_not_found"), True)
    data_inline = ctx.state.get(f"inline_vip {uniq}", f"inline_vip {uniq}")
    if not data_inline:
        return await callback.answer(langs("cbdata_not_found"), True)
    chat_id = int(data_inline["chat"])
    message_id = int(data_inline["_id"])
    clinet_id = int(data_pay["client_id"])
    userbot = ctx.session.get_session(clinet_id)
    trx_id = data_pay["trx_id"]
    if not transactions.get(trx_id):
        return await callback.answer(langs("cbdata_not_found"), True)
    try:
        await userbot.delete_messages(chat_id, message_id)
        del transactions[trx_id]
    except Exception as er:
        return await callback.answer(langs("cberror").format(client.gagal, str(er)))


async def monitor_payment(trx_id, langs, image_qris):
    await asyncio.sleep(3)
    await image_qris.delete()

    trans = transactions.get(trx_id)
    if not trans:
        return

    userbot = trans["userbot"]
    uniq = trans["uniq"]

    message_for_delete = ctx.state.get(f"inline_vip {uniq}", f"inline_vip {uniq}")
    if not message_for_delete:
        return

    _message_id = int(message_for_delete["_id"])
    _chat_id = int(message_for_delete["chat"])

    channel_list = trans["channel_list"]
    user_id = trans["user_id"]

    while True:
        await asyncio.sleep(1)

        if trx_id not in transactions:
            break

        trans = transactions[trx_id]

        if datetime.now(WaktuJakarta) > trans["expire_time"]:
            if not trans["done"]:
                try:
                    await userbot.send_message(
                        _chat_id, langs("inline_vip")["msg_timeout"].format(userbot.gagal, trx_id)
                    )
                    await userbot.delete_messages(
                        chat_id=_chat_id,
                        message_ids=_message_id,
                    )
                except Exception:
                    raise
                finally:
                    if trx_id in transactions:
                        del transactions[trx_id]
            break

        try:
            saweria_manager = SaweriaScraper()
            is_paid = await saweria_manager.check_paid_status(trx_id)

            if is_paid and not trans["done"]:
                trans["done"] = True

                try:
                    sukses_pay_msg = langs("inline_vip")["msg_sukses"].format(
                        trans["item_name"],
                        MessageHelpers.format_rupiah(trans["amount"]),
                        trx_id,
                        datetime.now(WaktuJakarta).strftime("%d/%m/%Y %H:%M"),
                    )
                    links_text = ""
                    for channel in channel_list:
                        channel_id = int(channel["id"])
                        channel_title = channel["title"]

                        try:
                            invite_link = await userbot.create_chat_invite_link(channel_id, member_limit=1)
                            links_text += f"**{channel_title}:** {invite_link.invite_link}\n"
                            if user_id not in await ctx.db.get_list_from_var(userbot.me.id, f"channelvip_{channel_id}"):
                                await ctx.db.add_to_var(userbot.me.id, f"channelvip_{channel_id}", user_id)

                        except Exception as er:
                            logger.error(traceback.format_exc())
                            error = langs("error").format(userbot.gagal, str(er))
                            links_text += f"**{channel_title}:** {error}\n"
                    sukses_pay_msg += links_text
                    sukses_pay_msg += langs("inline_vip")["msg_sukses2"]
                    await userbot.send_message(
                        _chat_id,
                        sukses_pay_msg,
                    )
                    await userbot.delete_messages(
                        chat_id=_chat_id,
                        message_ids=_message_id,
                    )

                except Exception as er:
                    logger.error(traceback.format_exc())
                    try:
                        await userbot.send_message(_chat_id, langs("error").format(userbot.gagal, str(er)))
                    except Exception:
                        pass

                finally:
                    if trx_id in transactions:
                        del transactions[trx_id]

                break

        except Exception:
            raise
