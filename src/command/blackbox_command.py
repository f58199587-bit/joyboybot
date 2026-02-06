import asyncio
import traceback

import src.config as config
from src.helpers import Tools, animate_proses
from src.logs import logger

BLACKBOX_CHAT_URL = "https://api.maelyn.sbs/api/blackbox/chat"
BLACKBOX_IMAGE_URL = "https://api.maelyn.sbs/api/blackbox/image"
BLACKBOX_IMAGINE_URL = "https://api.maelyn.sbs/api/blackbox/imagine"


async def blackbox_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    if len(message.command) < 2:
        return await proses.edit(langs("give_prompt").format(client.gagal))
    prompt = message.text.split(None, 1)[1]
    try:
        headers = {"mg-apikey": config.API_MAELYN}

        if message.reply_to_message and message.reply_to_message.photo:
            if len(message.command) < 2:
                return await proses.edit(langs("reply_photo").format(client.gagal))
            media_path = await message.reply_to_message.download()
            photo_url = await Tools.maelyn_upload(media_path)
            params = {"url": photo_url, "q": prompt}
            r = await Tools.fetch.get(BLACKBOX_IMAGE_URL, headers=headers, params=params)
            if r.status_code != 200:
                return await proses.edit(langs("error_status").format(client.gagal, r.status_code))
            data = r.json()
            return await proses.edit(data.get("result"))

        elif prompt.lower().startswith("generate "):
            if len(message.command) < 3:
                return await proses.edit(langs("give_prompt").format(client.gagal))
            prompt = prompt[9:].strip()
            params = {"prompt": prompt}
            r = await Tools.fetch.get(BLACKBOX_IMAGINE_URL, headers=headers, params=params)
            if r.status_code != 200:
                return await proses.edit(langs("error_status").format(client.gagal, r.status_code))
            data = r.json()
            img_url = data["result"]["url"]
            await message.reply_photo(img_url, caption=langs("upload_by").format(client.sukses, "BlackBox AI"))
            return await proses.delete()

        else:
            params = {"q": prompt}
            r = await Tools.fetch.get(BLACKBOX_CHAT_URL, headers=headers, params=params)
            if r.status_code != 200:
                return await proses.edit(langs("error_status").format(client.gagal, r.status_code))
            data = r.json()
            return await proses.edit(data.get("result"))

    except Exception as e:
        logger.error(traceback.format_exc())
        return await proses.edit(langs("error_status").format(client.gagal, e))


async def deepseek_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    prompt = client.get_text(message)
    if not prompt and not message.reply_to_message:
        return await proses.edit(langs("give_prompt").format(client.gagal))
    chat_id = message.chat.id

    async def chat_loop():
        try:
            headers = {"mg-apikey": config.API_MAELYN}
            params = {
                "q": prompt,
                "roleplay": "Kamu adalah asisten paling canggih yang berbahasa Indonesia gaul, dan jangan gunakan bahasa inggris sebelum saya memulai duluan",
                "uuid": chat_id,
            }
            url = "https://api.maelyn.sbs/api/deepseek/chat"
            r = await Tools.fetch.get(url, headers=headers, params=params)
            if r.status_code == 200:
                result = r.json()["result"].get("content")
                if len(result) > 4096:
                    with open(f"{prompt.split()[1]}.txt", "wb") as file:
                        file.write(result.encode("utf-8"))
                    reply = await message._client.send_document(chat_id, f"{prompt.split()[1]}.txt")

                    next_message = await message._client.ask(
                        chat_id,
                        langs("ai_ask_with").format("DeepSeek AI", prompt),
                        reply_to_message_id=reply.id,
                    )
                else:
                    if len(result) > 496:
                        caption = f"<blockquote expandable>{result}</blockquote>"
                    else:
                        caption = f"<blockquote>{result}</blockquote>"
                    next_message = await message._client.ask(
                        chat_id,
                        langs("ai_ask_with_2").format("DeepSeek AI", prompt, caption),
                    )
                    if not next_message.text and not next_message.caption:
                        return
                    if next_message.text.lower() == "stopped ask":
                        await next_message.reply(langs("conversation_ended"))
                        return
            else:
                return await proses.edit(langs("error_status").format(client.gagal, r.status_code))
        except Exception as e:
            logger.error(traceback.format_exc())
            return await proses.edit(langs("error").format(client.gagal, str(e)))

    try:
        await asyncio.wait_for(chat_loop(), timeout=120)
    except asyncio.TimeoutError:
        await message._client.send_message(chat_id, langs("conversation_timeout"))
