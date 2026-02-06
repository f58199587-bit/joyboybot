from uuid import uuid4

from src.config import ctx
from src.helpers import ButtonUtils, Tools, animate_proses


async def gempa_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    try:
        url = "https://api.siputzx.my.id/api/info/bmkg"
        result = await Tools.fetch.post(url)
        if result.status_code != 200:
            return await proses.edit(langs("error_status").format(client.gagal, result.status_code))
        data = result.json()["data"]
        uniq = f"{str(uuid4())}"
        ctx.state.set(uniq.split("-")[0], uniq.split("-")[0], data)
        inline = await ButtonUtils.send_inline_bot_result(
            message,
            message.chat.id,
            ctx.bot.me.username,
            f"inline_bmkg {uniq.split('-')[0]}",
        )
        if inline:
            return await proses.delete()
    except Exception as er:
        return await proses.edit(langs("error").format(client.gagal, str(er)))
