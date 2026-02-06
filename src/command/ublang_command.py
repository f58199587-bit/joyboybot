from src.config import ctx
from src.helpers import ButtonUtils, animate_proses


async def userbot_setlang_cmd(client, message, langs):
    proses = await animate_proses(message, client.proses, langs)
    try:
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            "inline_stublang",
        )
        if inline:
            return await proses.delete()
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))
