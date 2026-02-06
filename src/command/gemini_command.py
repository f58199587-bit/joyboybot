import traceback

import src.config as config
from src.helpers import Tools, animate_proses
from src.logs import logger

GEMINI_CHAT_URL = "https://api.maelyn.sbs/api/gemini/chat"
GEMINI_IMAGE_URL = "https://api.maelyn.sbs/api/gemini/image"
GEMINI_VIDEO_URL = "https://api.maelyn.sbs/api/gemini/video"


async def gemini_cmd(client, message, langs):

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
            r = await Tools.fetch.get(GEMINI_IMAGE_URL, headers=headers, params=params)
            if r.status_code != 200:
                return await proses.edit(langs("error_status").format(client.gagal, r.status_code))
            data = r.json()
            return await proses.edit(data.get("result"))
        elif message.reply_to_message and (
            message.reply_to_message.video,
            message.reply_to_message.animation,
        ):
            if len(message.command) < 2:
                return await proses.edit(langs("reply_video").format(client.gagal))
            media_path = await message.reply_to_message.download()
            video_url = await Tools.maelyn_upload(media_path)
            params = {"url": video_url, "q": prompt}
            r = await Tools.fetch.get(GEMINI_VIDEO_URL, headers=headers, params=params)
            if r.status_code != 200:
                return await proses.edit(langs("error_status").format(client.gagal, r.status_code))
            data = r.json()
            return await proses.edit(data.get("result"))

        else:
            params = {"q": prompt}
            r = await Tools.fetch.get(GEMINI_CHAT_URL, headers=headers, params=params)
            if r.status_code != 200:
                return await proses.edit(langs("error_status").format(client.gagal, r.status_code))
            data = r.json()
            return await proses.edit(data.get("result"))

    except Exception as e:
        logger.error(traceback.format_exc())
        return await proses.edit(langs("error").format(client.gagal, str(e)))
