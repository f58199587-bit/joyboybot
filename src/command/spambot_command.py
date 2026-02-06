from asyncio import sleep

from pyrogram import raw
from pyrogram.errors import FloodPremiumWait, FloodWait

from src.helpers import animate_proses


async def spam_bot(client, message, langs):

    await client.unblock_user("SpamBot")
    xin = await client.resolve_peer("SpamBot")
    msg = await animate_proses(message, client.proses, langs)
    await client.send_message("SpamBot", "/start")
    await sleep(1)
    async for status in client.search_messages("SpamBot", limit=1):
        isdone = status.text
        break
    else:
        isdone = None
    if isdone:
        result = status.text
        emoji = None
        if "Good news" in result or "Kabar baik" in result:
            emoji = f"{client.sukses}"
        if "afraid" in result or "khawatir" in result:
            emoji = f"{client.warn}"
        await client.send_message(
            message.chat.id,
            f"{emoji}**{result}**\n\n ~ {client.owner} **{client.me.first_name}**",
        )
        try:
            await client.invoke(raw.functions.messages.DeleteHistory(peer=xin, max_id=0, revoke=True))
        except (FloodWait, FloodPremiumWait) as e:
            await sleep(e.value)
            await client.invoke(raw.functions.messages.DeleteHistory(peer=xin, max_id=0, revoke=True))
    return await msg.delete()
