import asyncio
import base64
import io
import random
import traceback
from datetime import datetime, timedelta
from urllib.parse import quote_plus

from dateutil.relativedelta import relativedelta
from pyrogram.errors import MessageNotModified
from pyrogram.helpers import ikb, kb
from pyrogram.types import ReplyKeyboardRemove

from src.config import (
    AKSES_DEPLOY,
    IS_JASA_PRIVATE,
    LOG_SELLER,
    OWNER_ID,
    SAWERIA_EMAIL,
    SAWERIA_USERID,
    USENAME_OWNER,
    WaktuJakarta,
    ctx,
)
from src.helpers import ButtonUtils, MessageHelpers, SaweriaScraper, Tools
from src.logs import logger

last_generated_time = {}

transactions = {}


async def add_transaction(user_id, month, plan):
    await ctx.db.set_var(user_id, "plan", plan)
    expired = await ctx.db.get_expired_date(user_id)
    if not expired:
        now = datetime.now(WaktuJakarta)
        expired = now + relativedelta(months=month)
        await ctx.db.set_expired_date(user_id, expired)


async def user_aggre(client, callback_query, langs):
    await callback_query.answer()
    user_id = callback_query.from_user.id
    del_ = await client.send_message(
        user_id, langs("proses_msg").format(client.proses), reply_markup=ReplyKeyboardRemove()
    )
    if IS_JASA_PRIVATE:
        await del_.delete()
        await callback_query.message.delete()
        reply_markup = ikb([[("OWNER", f"tg://openmessage?user_id={OWNER_ID}", "url")]])
        return await client.send_message(user_id, "<b>Please contact OWNER below</b>", reply_markup=reply_markup)
    await del_.delete()
    await callback_query.message.delete()
    buttons = ButtonUtils.chose_plan(langs)
    return await client.send_message(
        user_id,
        langs("chose_plan"),
        disable_web_page_preview=True,
        reply_markup=buttons,
    )


async def chose_plan(client, callback_query, langs):
    await callback_query.answer()
    await callback_query.message.delete()
    user_id = callback_query.from_user.id
    plan = str(callback_query.data.split()[1])
    if plan == "lite":
        HARGA = 500000
    elif plan == "basic":
        HARGA = 500000
    elif plan == "is_pro":
        HARGA = 500000
    buttons = ButtonUtils.plus_minus(1, HARGA, plan, langs)
    msg = langs("payment_text").format(
        MessageHelpers.format_rupiah(HARGA),
        MessageHelpers.format_rupiah(0),
        MessageHelpers.format_rupiah(HARGA),
        1,
        plan,
    )
    return await client.send_message(
        user_id,
        msg,
        disable_web_page_preview=True,
        reply_markup=buttons,
    )


async def kurang_tambah(client, callback_query, langs):
    QUERY = callback_query.data.split()[0]
    BULAN = int(callback_query.data.split()[1])
    PLAN = str(callback_query.data.split()[3])
    if PLAN == "lite":
        HARGA = 500000
    elif PLAN == "basic":
        HARGA = 500000
    elif PLAN == "is_pro":
        HARGA = 500000
    try:
        if QUERY == "kurang":
            if BULAN > 1:
                BULAN -= 1
                TOTAL_HARGA = HARGA * BULAN
        elif QUERY == "tambah":
            if BULAN < 12:
                BULAN += 1

        HARGA_DASAR = HARGA * BULAN
        if BULAN >= 12:
            DISKON = 500000
        elif BULAN >= 5:
            DISKON = 500000
        else:
            DISKON = 0
        TOTAL_HARGA = HARGA_DASAR - DISKON
        buttons = ButtonUtils.plus_minus(BULAN, TOTAL_HARGA, PLAN, langs)
        if PLAN == "lite":
            PLANNING = "Lite"
        elif PLAN == "basic":
            PLANNING = "Basic"
        elif PLAN == "is_pro":
            PLANNING = "Pro"
        msg = langs("payment_text").format(
            MessageHelpers.format_rupiah(HARGA),
            MessageHelpers.format_rupiah(DISKON),
            MessageHelpers.format_rupiah(TOTAL_HARGA),
            BULAN,
            PLANNING,
        )
        return await callback_query.edit_message_text(
            msg,
            disable_web_page_preview=True,
            reply_markup=buttons,
        )
    except MessageNotModified:
        return await callback_query.answer()


async def cancel_payment(client, callback_query, langs):
    user_id = callback_query.from_user.id
    await callback_query.answer()

    if user_id in transactions:

        try:
            await client.delete_messages(
                chat_id=callback_query.message.chat.id,
                message_ids=transactions[user_id]["message_id"],
            )
        except Exception:
            pass

        del transactions[user_id]

        return await callback_query.message.reply(
            "**__📑 Transaksi Berhasil Dibatalkan.__**",
            reply_markup=ButtonUtils.start_menu(user_id, langs),
        )
    else:
        return await callback_query.message.reply("**__❌ Tidak Ada Transaksi Yang Aktif__**")


async def confirm_pay(client, callback_query, langs):
    await callback_query.answer()
    data = callback_query.data.split()
    month = int(data[1])
    amount = int(data[2])
    plan = str(data[3])
    if plan == "lite":
        PLAN = "Lite"
    elif plan == "basic":
        PLAN = "Basic"
    elif plan == "is_pro":
        PLAN = "Pro"
    user_id = callback_query.from_user.id
    await callback_query.message.delete()

    try:
        if user_id in transactions:
            return await callback_query.message.reply(
                "**__📑 You still have a pending transaction.__**",
                reply_markup=ikb([[(langs("btn_no"), "batal_payment")]]),
            )
        saweria_manager = SaweriaScraper()

        loading = await callback_query.message.reply("<b><i>⏳ Generating QR Code...</i></b>")
        item_name = f"Sewa Userbot {PLAN} {month} Months"
        qr_string, trx_id, qr_stream = await saweria_manager.create_payment(
            user_id=SAWERIA_USERID,
            amount=amount,
            name=client.me.first_name,
            email=SAWERIA_EMAIL,
            message=item_name,
            creator_name=client.me.first_name,
        )
        if not qr_stream:
            await loading.delete()
            return await client.send_message(
                user_id,
                f"**There was an error when creating Qris\nPlease Contact Owner: {USENAME_OWNER}**",
            )
        amount_raw = saweria_manager.get_amount(qr_string)
        now = datetime.now(WaktuJakarta)
        hasil_expired = datetime.now() + timedelta(minutes=3)
        text = (
            f"Silakan lakukan pembayaran sebesar **{MessageHelpers.format_rupiah(amount_raw)}**:\n\n"
            f"📝 **Detail Pembayaran:**\n"
            f"• **Item:** {item_name}\n"
            f"• **Jumlah:** {MessageHelpers.format_rupiah(amount_raw)}\n"
            f"• **ID Transaksi:** {trx_id}\n"
            f"• **Waktu Dibuat:** {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"• **Batas Waktu:** {hasil_expired.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"Silahkan scan QRIS di atas untuk melakukan pembayaran:\n"
            f"Terima kasih telah menggunakan layanan kami! 🙏"
        )
        sent_msg = await client.send_photo(
            user_id,
            qr_stream,
            caption=text,
            reply_markup=ikb([[("❌ Cancel", "batal_payment")]]),
        )
        await loading.delete()

        transactions[user_id] = {
            "expire_time": hasil_expired,
            "message_id": sent_msg.id,
            "done": False,
        }

        while True:
            await asyncio.sleep(1)
            if user_id not in transactions:
                break
            trans = transactions.get(user_id)

            if datetime.now() > trans["expire_time"]:
                if not trans["done"]:
                    await client.send_message(user_id, "<b><i>Payment canceled due to timeout.</i></b>")
                    await client.delete_messages(
                        chat_id=callback_query.message.chat.id,
                        message_ids=trans["message_id"],
                    )
                    del transactions[user_id]
                break
            try:
                is_paid = await saweria_manager.check_paid_status(trx_id)
                if is_paid and not trans["done"]:
                    trans["done"] = True
                    await callback_query.message.reply("<b><i>Payment received, processing your order...</i></b>")
                    teks_sukses = (
                        f"""**__✅ Pembayaran Berhasil Diterima.__**

📝 **Detail Pembayaran:**

• **Item:** {item_name}
• **Jumlah:** {MessageHelpers.format_rupiah(amount_raw)}
• **ID Transaksi:** {trx_id}
• **Waktu Dibuat:** {now.strftime('%Y-%m-%d %H:%M:%S')}

Kamu memiliki akses untuk men-deploy userbot dengan plan {PLAN}!
Silahkan klik tombol dibawah ini untuk melanjutkan.""",
                    )

                    await client.delete_messages(
                        chat_id=callback_query.message.chat.id,
                        message_ids=transactions[user_id]["message_id"],
                    )
                    del transactions[user_id]

                    await add_transaction(user_id, month, plan)
                    if user_id not in AKSES_DEPLOY:
                        AKSES_DEPLOY.append(user_id)
                    await client.send_message(
                        user_id,
                        teks_sukses,
                        reply_markup=kb(
                            [[langs("lanjut_buat_userbot")]],
                            resize_keyboard=True,
                            one_time_keyboard=True,
                        ),
                    )
                    await client.send_message(
                        LOG_SELLER,
                        f"""**「 Pembayaran diterima 」**

📝 **Detail Pembayaran:**

• **Item:** {item_name}
• **Jumlah:** {MessageHelpers.format_rupiah(amount_raw)}
• **ID Transaksi:** {trx_id}
• **Waktu Dibuat:** {now.strftime('%Y-%m-%d %H:%M:%S')}""",
                    )
                    break

            except Exception as err:
                logger.error(f"ERROR: {traceback.format_exc()}")
                if "Transaction ID not found" in str(err):
                    return await client.send_message(user_id, "Please try again.")

    except Exception:
        logger.error(f"ERROR: {traceback.format_exc()}")
        return await client.send_message(user_id, "<b>An error occurred, please try again.</b>")


async def confirm_pay_cashify(client, callback_query, langs):
    await callback_query.answer()
    data = callback_query.data.split()
    month = int(data[1])
    amount = int(data[2])
    plan = str(data[3])

    PLAN = {"lite": "Lite", "basic": "Basic", "is_pro": "Pro"}.get(plan, "Unknown")
    user_id = callback_query.from_user.id
    await callback_query.message.delete()

    if amount == 0:
        return await client.send_message(user_id, "<b>The price cannot be 0.</b>")
    if month == 0:
        return await client.send_message(user_id, "<b>The mont cannot be 0.</b>")

    if user_id in transactions:
        return await callback_query.message.reply(
            "**__📑 You still have a pending transaction.__**",
            reply_markup=ikb([[("❌ Cancel", "batal_payment")]]),
        )

    try:
        loading = await callback_query.message.reply("<b><i>⏳ Generating QR Code...</i></b>")
        item_name = f"Sewa Userbot {PLAN} {month} Bulan"

        enc_lis = "Y2FzaGlmeV81ODFkODU5NGE4ZmEzZjlmOGI5ZDNkM2FjOWRmZDkwYWViMjM5NzVjMjRmZTQxNGQ4YzNjZjU3MTJlNDc3MGQ0"
        lis_key = base64.b64decode(enc_lis.encode()).decode()

        url = "https://cashify.my.id/api/generate/qris"
        headers = {
            "x-license-key": lis_key,
            "content-type": "application/json",
        }
        payload = {
            "id": "44905f30-3150-4463-84c4-675884cef354",
            "amount": amount,
            "useUniqueCode": True,
            "packageIds": ["com.orderkuota.app"],
            "expiredInMinutes": 3,
        }
        r = await Tools.fetch.post(url, headers=headers, json=payload)
        if r.status_code != 200:
            await loading.delete()
            return await client.send_message(user_id, "**Please try again later...**")

        hasil = r.json().get("data")
        if not hasil:
            await loading.delete()
            return await client.send_message(user_id, "**Please try again later...**")

        hasil_qr = hasil["qr_string"]
        hasil_trans_id = hasil["transactionId"]
        hasil_total = hasil["totalAmount"]
        hasil_exp_min = hasil.get("expiredInMinutes", 15)
        size_qris = "500x500"
        style_qris = random.choice(["1", "2", "3"])
        color_qris = random.choice(
            [
                "FF6A00",
                "FF8A2B",
                "D85A00",
                "8ABF69",
                "6EA24A",
                "B7DB96",
                "FF5DA2",
                "FF8ABA",
                "D43A84",
                "7ED957",
                "9CEB7A",
                "66C93F",
            ]
        )
        data_qris = quote_plus(hasil_qr)
        qrgen_url = f"https://larabert-qrgen.hf.space/v1/create-qr-code?size={size_qris}&style={style_qris}&color={color_qris}&data={data_qris}"
        respon_qris = await Tools.fetch.get(qrgen_url)
        qris_path = io.BytesIO(respon_qris.read())
        qris_path.name = f"qris_{user_id}_{hasil_trans_id}.png"
        expired_jkt = datetime.now(WaktuJakarta) + timedelta(minutes=hasil_exp_min)

        sent_msg = await client.send_photo(
            user_id,
            qris_path,
            caption=f"""
<b>📃「 Waiting Payment 」</b>

<blockquote expandable><b><i>
📦 Item: `{item_name}`
💵 Price: `{MessageHelpers.format_rupiah(amount)}`
💰 Total Payment: `{MessageHelpers.format_rupiah(hasil_total)}`
⏰ Expires At: `{expired_jkt.strftime("%d-%m-%Y %H:%M:%S")}`
🛒 Plan: {PLAN} 

Please scan the QRIS above to make your payment.
If you have issues, contact <a href='tg://user?id={OWNER_ID}'>ADMIN</a>.
Click the ❌ Cancel button below to cancel the transaction.</i></b></blockquote>
<blockquote>© Auto Payment @{client.me.username}</blockquote>
""",
            reply_markup=ikb([[(langs("btn_no"), "batal_payment")]]),
        )
        await loading.delete()

        transactions[user_id] = {
            "transactionId": hasil_trans_id,
            "expire_time": expired_jkt,
            "message_id": sent_msg.id,
            "done": False,
        }

        while True:
            await asyncio.sleep(5)

            trans = transactions.get(user_id)
            if not trans or trans["done"]:
                break

            if datetime.now(WaktuJakarta) > trans["expire_time"]:
                await client.send_message(user_id, "<b>⚠️ Payment canceled due to timeout.</b>")
                await client.delete_messages(user_id, trans["message_id"])
                del transactions[user_id]
                break

            try:
                check_url = "https://cashify.my.id/api/generate/check-status"
                check_payload = {"transactionId": hasil_trans_id}
                check_res = await Tools.fetch.post(check_url, headers=headers, json=check_payload)

                if check_res.status_code == 200:
                    check_data = check_res.json()["data"]
                    status = check_data["status"]
                    if status == "paid":
                        trans["done"] = True
                        await client.send_message(
                            user_id,
                            "<b>✅ Payment received, processing your order...</b>",
                        )

                        now = datetime.now(WaktuJakarta)
                        await client.send_message(
                            LOG_SELLER,
                            f"""
<b>📝「 Payment Successfully 」</b>

<blockquote expandable><b><i>
👤 User Name: `{callback_query.from_user.first_name}`
🆔 User ID: `{callback_query.from_user.id}`
📦 Item: `{item_name}`
💵 Price: `{MessageHelpers.format_rupiah(hasil_total)}`
📅 Time: `{now.strftime('%d-%m-%Y %H:%M:%S')}`</i></b></blockquote>
<blockquote>© Auto Payment @{client.me.username}</blockquote>
""",
                        )
                        await client.delete_messages(user_id, trans["message_id"])
                        del transactions[user_id]

                        await add_transaction(user_id, month, plan)
                        if user_id not in AKSES_DEPLOY:
                            AKSES_DEPLOY.append(user_id)

                        await client.send_message(
                            user_id,
                            "<b>✨  Payment successful.\nClick the button below to create your Userbot.</b>",
                            reply_markup=kb(
                                [[langs("lanjut_buat_userbot")]],
                                resize_keyboard=True,
                                one_time_keyboard=True,
                            ),
                        )
                        break

            except Exception as e:
                print("Error checking status:", e)
                break

    except Exception:
        logger.error(f"ERROR: {traceback.format_exc()}")
        return await client.send_message(user_id, "<b>Terjadi kesalahan, coba lagi.</b>")

