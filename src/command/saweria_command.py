import asyncio
from datetime import datetime, timedelta

from src.config import ctx
from src.helpers import MessageHelpers, SaweriaScraper, Tools, animate_proses

transactions = {}


async def saweria_cmd(client, message, langs):

    saweria_manager = SaweriaScraper()

    proses = await animate_proses(message, client.proses, langs)
    args = ["login", "qris"]
    command = message.command

    if len(command) < 2 or command[1] not in args:
        return await proses.edit(langs("saweria_valid_cmd").format(client.gagal, message.text.split()[0]))
    if command[1] == "login":
        if not message.reply_to_message:
            return await proses.edit(langs("saweria_login_format").format(client.gagal, message.text.split()[0]))
        email, username = Tools.parse_text(message.reply_to_message)

        saweria_userid = await saweria_manager.get_user_id(username)
        if saweria_userid is None:
            return await proses.edit(langs("error_status").format(client.gagal, saweria_userid))
        data = {
            "saweria_userid": saweria_userid,
            "saweria_email": email,
            "saweria_username": username,
        }
        await ctx.db.set_var(client.me.id, "SAWERIA_ACCOUNT", data)
        caption = f"{client.sukses}**Saweria Info**\n\n"
        caption += f"**Username**: `{username}`\n"
        caption += f"**UserID**: `{saweria_userid}`\n"
        return await proses.edit(caption)
    elif command[1] == "qris":
        info = await ctx.db.get_var(client.me.id, "SAWERIA_ACCOUNT")
        if not info:
            return await proses.edit(langs("saweria_need_login").format(client.gagal, message.text.split()[0]))
        if len(command) < 4:
            return await proses.edit(langs("saweria_qris_valid").format(client.gagal, message.text.split()[0]))
        try:
            amount = int(command[2])
        except ValueError:
            return await proses.edit(langs("give_number").format(client.gagal))
        if amount < 1000:
            return await proses.edit(f"{client.gagal}**Minimal harga 1000 TOLOL**")
        desc = " ".join(command[3:])
        saweria_email = info["saweria_email"]
        saweria_userid = info["saweria_userid"]
        qr_string, trx_id, qr_stream = await saweria_manager.create_payment(
            user_id=saweria_userid,
            amount=amount,
            name=client.me.first_name,
            email=saweria_email,
            message=desc,
            creator_name=client.me.first_name,
        )
        if not qr_stream:
            return await proses.edit(langs("error_status").format(client.gagal, qr_stream))
        hasil_expired = datetime.now() + timedelta(minutes=3)
        amount_raw = saweria_manager.get_amount(qr_string)
        caption = langs("saweria_wait_pay").format(
            client.profil,
            desc,
            client.net,
            MessageHelpers.format_rupiah(amount),
            client.speed,
            MessageHelpers.format_rupiah(amount_raw),
            client.warn,
            hasil_expired,
            ctx.bot.me.username,
        )
        sent = await message.reply_photo(
            qr_stream,
            caption=caption,
        )
        await proses.delete()
        transactions[trx_id] = {
            "expire_time": hasil_expired,
            "message_id": sent.id,
            "done": False,
        }
        while True:
            await asyncio.sleep(1)
            trans = transactions.get(trx_id)
            if not trans or trans["done"]:
                break
            if datetime.now() > trans["expire_time"]:
                if not trans["done"]:
                    await client.send_message(
                        message.chat.id,
                        langs("payment_timeout").format(client.gagal),
                    )
                    await client.delete_messages(
                        chat_id=message.chat.id,
                        message_ids=trans["message_id"],
                    )
                    del transactions[trx_id]
                break
            try:
                is_paid = await saweria_manager.check_paid_status(trx_id)
                if is_paid and not trans["done"]:
                    trans["done"] = True
                    await message.edit_or_reply(
                        langs("saweria_pay_receive").format(
                            client.sukses,
                            client.profil,
                            desc,
                            client.net,
                            MessageHelpers.format_rupiah(amount),
                            client.speed,
                            MessageHelpers.format_rupiah(amount_raw),
                        ),
                    )
                    await client.delete_messages(
                        chat_id=message.chat.id,
                        message_ids=transactions[trx_id]["message_id"],
                    )
                    del transactions[trx_id]
                    break

            except Exception as e:
                print(f"Error checking payment: {e}")
                if trx_id in transactions:
                    del transactions[trx_id]
                await message.edit_or_reply(langs("error").format(client.gagal, str(e)))
                break
