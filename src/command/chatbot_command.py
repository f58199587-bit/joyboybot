import asyncio
import re
import traceback

from pyrogram import enums, errors

from src.config import API_MAELYN, ctx
from src.helpers import HTML, Tools
from src.logs import logger

costum_font = "€¥£¢𝑎𝑏𝑐𝑑𝑒𝑓𝑔𝒉𝑖𝑗𝑘𝑙𝑚𝑛𝑜𝑝𝑞𝑟𝑠𝑡𝑢𝑣𝑤𝑥𝑦𝑧𝐴𝐵𝐶𝐷𝐸𝐹𝐺𝐻𝐼𝐽𝐾𝐿𝑀𝑁𝑂𝑃𝑄𝑅𝑆𝑇𝑈𝑉𝑊𝑋𝑌𝑍𝘢𝘣𝘤𝘥𝘦𝘧𝘨𝘩𝘪𝘫𝘬𝘭𝘮𝘯𝘰𝘱𝘲𝘳𝘴𝘵𝘶𝘷𝘸𝘹𝘺𝘻𝘈𝘉𝘊𝘋𝘌𝘍𝘎𝘏𝘐𝘑𝘒𝘓𝘔𝘕𝘖𝘗𝘘𝘙𝘚𝘛𝘜𝘝𝘞𝘟𝘠𝘡𝕒𝕓𝕔𝕕𝕖𝕗𝕘𝕙𝕚𝕛𝕜𝕝𝕞𝕟𝕠𝕡𝕢𝕣𝕤𝕥𝕦𝕧𝕨𝕩𝕪𝕫𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆ℙℚℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ×̰͓̰̈́̈́̈́̈́ⓐⓑⓒⓓⓔⓕⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩⒶⒷⒸⒹⒺⒻⒼⒽⒾⒿⓀⓁⓂⓃⓄⓅⓆⓇⓈⓉⓊⓋⓌⓍⓎⓏ🅐🅑🅒🅓🅔🅕🅖🅗🅘🅙🅚🅛🅜🅝🅞🅟🅠🅡🅢🅣🅤🅥🅦🅧🅨🅩🅐🅑🅒🅓🅔🅕🅖🅗🅘🅙🅚🅛🅜🅝🅞🅟🅠🅡🅢🅣🅤🅥🅦🅧🅨🅩🄰🄱🄲🄳🄴🄵🄶🄷🄸🄹🄺🄻🄼🄽🄾🄿🅀🅁🅂🅃🅄🅅🅆🅇🅈🅉🄰🄱🄲🄳🄴🄵🄶🄷🄸🄹🄺🄻🄼🄽🄾🄿🅀🅁🅂🅃🅄🅅🅆🅇🅈🅉🅰🅱🅲🅳🅴🅵🅶🅷🅸🅹🅺🅻🅼🅽🅾🅿🆀🆁🆂🆃🆄🆅🆆🆇🆈🆉🅰🅱🅲🅳🅴🅵🅶🅷🅸🅹🅺🅻🅼🅽🅾🅿🆀🆁🆂🆃🆄🆅🆆🆇🆈🆉🇦 🇧 🇨 🇩 🇪 🇫 🇬 🇭 🇮 🇯 🇰 🇱 🇲 🇳 🇴 🇵 🇶 🇷 🇸 🇹 🇺 🇻 🇼 🇽 🇾 🇿 🇦 🇧 🇨 🇩 🇪 🇫 🇬 🇭 🇮 🇯 🇰 🇱 🇲 🇳 🇴 🇵 🇶 🇷 🇸 🇹 🇺 🇻 🇼 🇽 🇾 🇿 ᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘϙʀᴛᴜᴠᴡʏᴢᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘϙʀᴛᴜᴠᴡʏᴢᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖᵠʳˢᵗᵘᵛʷˣʸᶻᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖᵠʳˢᵗᵘᵛʷˣʸᶻᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖᵠʳˢᵗᵘᵛʷˣʸᶻᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘϙʀᴛᴜᴠᴡʏᴢᗩᗷᑕᗞᗴᖴᏀᕼᏆᒍᏦしᗰᑎᝪᑭᑫᖇᔑᎢᑌᐯᗯ᙭ᎩᏃᗩᗷᑕᗞᗴᖴᏀᕼᏆᒍᏦしᗰᑎᝪᑭᑫᖇᔑᎢᑌᐯᗯ᙭ᎩᏃᎪᏴᏟᎠᎬҒᏀᎻᏆᎫᏦᏞᎷΝϴᏢϘᎡՏͲႮᏙᏔХᎽᏃᎪᏴᏟᎠᎬҒᏀᎻᏆᎫᏦᏞᎷΝϴᏢϘᎡՏͲႮᏙᏔХᎽᏃａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝙖𝙗𝙘𝙙𝙚𝙛𝙜𝙝𝙞𝙟𝙠𝙡𝙢𝙣𝙤𝙥𝙦𝙧𝙨𝙩𝙪𝙫𝙬𝙭𝙮𝙯𝘼𝘽𝘾𝘿𝙀𝙁𝙂𝙃𝙄𝙅𝙆𝙇𝙈𝙉𝙊𝙋𝙌𝙍𝙎𝙏𝙐𝙑𝙒𝙓𝙔𝙕𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝚀𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚉𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙𝒂𝒃𝒄𝒅𝒆𝒇𝒈𝒉𝒊𝒋𝒌𝒍𝒎𝒏𝒐𝒑𝒒𝒓𝒔𝒕𝒖𝒗𝒘𝒙𝒚𝒛𝑨𝑩𝑪𝑫𝑬𝑭𝑮𝑯𝑰𝑱𝑲𝑳𝑴𝑵𝑶𝑷𝑸𝑹𝑺𝑻𝑼𝑽𝑾𝑿𝒀𝒁💦"
BLACKLIST_KATA = []

for a in costum_font:
    BLACKLIST_KATA.append(a)


def is_url(text: str):
    pattern = r"(?:https?://)?(?:www\.)?[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:[/?]\S+)?|tg://\S+$"
    return re.findall(pattern, text)


async def autorep_cmd(client, message, langs):

    if len(message.command) < 2:
        return await message.reply(
            f"<b>Usage: `{message.text.split()[0]} on | off | status | role | ignoreadmin | reignoreadmin`</b>"
        )

    cmd = message.command[1].lower()

    if cmd == "on":
        if message.chat.type in [enums.ChatType.PRIVATE, enums.ChatType.BOT]:
            return await message.reply("<b>Please enable in group.</b>")
        if message.chat.id in await ctx.db.get_list_from_var(client.me.id, "CHATBOT_REPLY"):
            return await message.reply(f"**Chat already in database.**")
        await ctx.db.add_to_var(client.me.id, "CHATBOT_REPLY", message.chat.id)
        return await message.reply(f"<b> Chatbot turned on in this group.</b>")

    elif cmd == "off":
        if len(message.command) < 3:
            if message.chat.type in [enums.ChatType.PRIVATE, enums.ChatType.BOT]:
                return await message.reply("<b>Please enable in group.</b>")
            chat_id = message.chat.id
            if chat_id not in await ctx.db.get_list_from_var(client.me.id, "CHATBOT_REPLY"):
                return await message.reply(f"**`{chat_id}` is not found!**")
            await ctx.db.remove_from_var(client.me.id, "CHATBOT_REPLY", chat_id)
            name = (await client.get_chat(chat_id)).title
            return await message.reply(f"<b>Turned off chatbot for chat: {name}</b>")
        else:
            if message.command[2] == "all":
                for cid in await ctx.db.get_list_from_var(client.me.id, "CHATBOT_REPLY"):
                    await ctx.db.remove_from_var(client.me.id, "CHATBOT_REPLY", cid)
                return await message.reply(f"<b>All chatbot group lists cleared.</b>")
            else:
                try:
                    chat_id = int(message.command[2])
                except ValueError:
                    return await message.reply(f"**Invalid chat ID `{message.command[2]}`.**")
                if chat_id not in await ctx.db.get_list_from_var(client.me.id, "CHATBOT_REPLY"):
                    return await message.reply(f"`{chat_id}` **Not found!**")
                await ctx.db.remove_from_var(client.me.id, "CHATBOT_REPLY", chat_id)
                name = (await client.get_chat(chat_id)).title
                return await message.reply(f"<b>Turned off chatbot for chat: {name}</b>")
    elif cmd == "status":
        chats = await ctx.db.get_list_from_var(client.me.id, "CHATBOT_REPLY")
        if not chats:
            return await message.reply(f"<b>No active groups using chatbot.</b>")
        msg = ""
        for i, chat_id in enumerate(chats, 1):
            try:
                chat = await client.get_chat(chat_id)
                msg += f"<b>{i}. {chat.title} | `{chat.id}`</b>\n"
            except Exception:
                continue
        return await message.reply(msg or f"<b>All active groups inaccessible.</b>")

    elif cmd == "role":
        if not message.reply_to_message:
            return await message.reply(f"<b>Usage: reply to a message → `{message.text.split()[0]} role`</b>")
        role = message.reply_to_message.text or message.reply_to_message.caption
        await ctx.db.set_var(client.me.id, "ROLE_CHATBOT", role)
        return await message.reply(f"<b>Role set to:</b> <code>{role}</code>")

    elif cmd == "ignore":
        reply = message.reply_to_message
        try:
            target = reply.from_user.id if reply else message.text.split()[2]
        except (AttributeError, IndexError):
            return await message.reply(f"<b>You need to specify a user (either by reply or username/ID)!</b>")
        try:
            user = await client.get_users(target)
        except (
            errors.PeerIdInvalid,
            KeyError,
            errors.UsernameInvalid,
            errors.UsernameNotOccupied,
        ):
            return await message.reply(f"<b>You need meet before interact!!</b>")
        user_id = user.id
        if user_id in await ctx.db.get_list_from_var(client.me.id, "CHATBOT_IGNORE"):
            return await message.reply(f"**User already ignored chatbot.**")
        await ctx.db.add_to_var(client.me.id, "CHATBOT_IGNORE", user_id)
        return await message.reply(f"<b>Chatbot will now ignore {user_id} in this group.</b>")
    elif cmd == "reignore":
        reply = message.reply_to_message
        try:
            target = reply.from_user.id if reply else message.text.split()[2]
        except (AttributeError, IndexError):
            return await message.reply(f"<b>You need to specify a user (either by reply or username/ID)!</b>")
        try:
            user = await client.get_users(target)
        except (
            errors.PeerIdInvalid,
            KeyError,
            errors.UsernameInvalid,
            errors.UsernameNotOccupied,
        ):
            return await message.reply(f"<b>You need meet before interact!!</b>")
        user_id = user.id
        if user_id not in await ctx.db.get_list_from_var(client.me.id, "CHATBOT_IGNORE"):
            return await message.reply(f"**User not found in database.**")

        await ctx.db.remove_from_var(client.me.id, "CHATBOT_IGNORE_ADMIN", user_id)
        return await message.reply(f"<b>Chatbot will now respond {user_id} again in this group.</b>")
    elif cmd == "admin":
        if len(message.command) < 3:
            return await message.reply(f"**Please give query on or off.**")
        query = message.text.split()[2]
        if query.lower() == "on":
            if await ctx.db.get_var(client.me.id, "CHATBOT_ADMIN"):
                await ctx.db.remove_var(client.me.id, "CHATBOT_ADMIN")
                return await message.reply(f"**Chatbot will respond message from admins now.**")
            else:
                return await message.reply(f"**Chatbot respond from admins already enable.**")
        elif query.lower() == "off":
            if not await ctx.db.get_var(client.me.id, "CHATBOT_ADMIN"):
                await ctx.db.set_var(client.me.id, "CHATBOT_ADMIN", True)
                return await message.reply(f"**Chatbot will pass message from admins now.**")
            else:
                return await message.reply(f"**Chatbot respond from admins already disable.**")
        else:
            return await message.reply(f"**Please give query on or off.**")
    elif cmd == "reply":
        if len(message.command) < 3:
            return await message.reply(f"**Please give query on or off.**")
        query = message.text.split()[2]
        if query.lower() == "on":
            if not await ctx.db.get_var(client.me.id, "CHATBOT_REPLY"):
                await ctx.db.set_var(client.me.id, "CHATBOT_REPLY", True)
                return await message.reply(f"**Chatbot will respond all chats if someone reply your messages.**")
            else:
                return await message.reply(f"**Chatbot reply user for all chats already enable.**")
        elif query.lower() == "off":
            if await ctx.db.get_var(client.me.id, "CHATBOT_REPLY"):
                await ctx.db.remove_var(client.me.id, "CHATBOT_REPLY")
                return await message.reply(f"**Chatbot reply user for all chats disable.**")
            else:
                return await message.reply(f"**Chatbot reply user for all chats already disable.**")
        else:
            return await message.reply(f"**Please give query on or off.**")

    else:
        return await message.reply(
            f"<b>Usage: `{message.text.split()[0]} on | off | status | role | ignoreadmin | reignoreadmin`</b>"
        )


async def get_ai_reply(client, prompt: str) -> str:
    ROLE = (
        await ctx.db.get_var(client.me.id, "ROLE_CHATBOT")
        or "galak judes cools balas singkat tapi tetap jelas , jangan menggunakan kata saya aku kamu anda tapi  lu gw"
    )
    text = HTML.clean_text(prompt)
    headers = {
        "mg-apikey": API_MAELYN,
    }

    params = {"q": text, "roleplay": ROLE}
    try:
        resp = await Tools.fetch.get("https://api.maelyn.sbs/api/gptrp", headers=headers, params=params)
        if resp.status_code != 200:
            return "⚠️ AI error"
        data = resp.json()
        return data.get("result")

    except Exception:
        logger.error(traceback.format_exc())
        return "⚠️ Terjadi kesalahan sistem."


async def auto_reply_trigger(client, message, langs):
    text = message.text or message.caption
    active = await ctx.db.get_list_from_var(client.me.id, "CHATBOT_REPLY")
    if message.chat.id not in active:
        return
    if not text:
        return
    for word in BLACKLIST_KATA:
        if word in text:
            return
    if is_url(text):
        return
    await client.send_chat_action(message.chat.id, enums.ChatAction.TYPING)
    response = await get_ai_reply(client, text)

    if response:
        try:
            await message.reply(response)
        except errors.FloodWait as e:
            await asyncio.sleep(e.value)
            await message.reply(response)

    return await client.send_chat_action(message.chat.id, enums.ChatAction.CANCEL)


"""
async def auto_reply_trigger(client, message, langs):
    text = message.text or message.caption
    active = await ctx.db.get_var(client.me.id, "CHATBOT_REPLY")
    if not active:
        return
    print("lanjut")
    if (
        message.reply_to_message
        and (message.reply_to_message.from_user or message.reply_to_message.sender_chat)
        and (
            message.reply_to_message.from_user or message.reply_to_message.sender_chat
        ).id
        == client.me.id
    ):
            if text:
                for word in BLACKLIST_KATA:
                    if word in text:
                        return
                if validator.is_url(text) or validator.is_text_abnormal(text):
                    return
                await client.send_chat_action(message.chat.id, enums.ChatAction.TYPING)
                response = await get_ai_reply(text)

                if not response:
                    return await client.send_chat_action(
                        message.chat.id, enums.ChatAction.CANCEL
                    )
                try:
                    await message.reply(response)
                except errors.FloodWait as e:
                    await asyncio.sleep(e.value)
                    await message.reply(response)
                return await client.send_chat_action(
                    message.chat.id, enums.ChatAction.CANCEL
                )
            else:
                return await reply_same_type(message)
    elif client.me.username and (
        (message.text and client.me.username in message.text)
        or (message.caption and client.me.username in message.caption)
    ):
        mention = message.from_user.mention()
        caption_text = (message.caption or "").replace(client.me.username, mention)
        if message.text:
            for word in BLACKLIST_KATA:
                if word in text:
                    return
            if validator.is_url(text) or validator.is_text_abnormal(text):
                return
            await client.send_chat_action(message.chat.id, enums.ChatAction.TYPING)
            response = await get_ai_reply(text)

            if response:
                try:
                    await message.reply(response)
                except errors.FloodWait as e:
                    await asyncio.sleep(e.value)
                    await message.reply(response)

            return await client.send_chat_action(
                message.chat.id, enums.ChatAction.CANCEL
            )
        else:
            return await reply_same_type(message, mention_text=caption_text)
"""
