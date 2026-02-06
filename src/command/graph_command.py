from telegraph.aio import Telegraph

from src.config import ctx
from src.helpers import Tools, animate_proses


def format_size(size_in_bytes):
    for unit in ["B", "KB", "MB", "GB"]:
        if size_in_bytes < 1024.0:
            return f"{size_in_bytes:.2f} {unit}"
        size_in_bytes /= 1024.1024


async def post_to_telegraph(is_media: bool, title=None, content=None, media=None):
    telegraph = Telegraph()
    if telegraph.get_access_token() is None:
        await telegraph.create_account(short_name=ctx.bot.me.username)
    if is_media:
        response = await telegraph.upload_file(media)
        return f"https://img.yasirweb.eu.org{response[0]['src']}"
    response = await telegraph.create_page(
        title,
        html_content=content,
        author_url=f"https://t.me/{ctx.bot.me.username}",
        author_name=ctx.bot.me.username,
    )
    return f"https://graph.org/{response['path']}"


async def tg_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if not message.reply_to_message:
        return await proses.edit(langs("reply_needed").format(client.gagal))
    if message.reply_to_message.text:
        page_title = f"{client.me.first_name} {client.me.last_name or ''}"
        page_text = message.reply_to_message.text
        page_text = page_text.replace("\n", "<br>")
        try:
            url = await post_to_telegraph(False, page_title, page_text)
        except Exception as exc:
            return await proses.edit(langs("error").format(client.gagal, str(exc)))
        return await proses.edit(
            langs("result_text").format(client.sukses, url),
            disable_web_page_preview=True,
        )
    else:
        data = Tools.get_file_id(message.reply_to_message)
        file_size = data.get("file_size")
        if file_size > 100 * 1024 * 1024:
            return await proses.edit(langs("unsupported_type").format(client.gagal))
        try:
            url = await Tools.upload_media(message)
        except Exception as exc:
            return await proses.edit(langs("error").format(client.gagal, str(exc)))
        return await proses.edit(
            langs("result_text").format(client.sukses, url),
            disable_web_page_preview=True,
        )
