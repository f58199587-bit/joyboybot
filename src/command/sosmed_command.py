import os
import traceback
from itertools import islice
from typing import List

from pyrogram import enums
from pyrogram.errors import ChatForwardsRestricted
from pyrogram.types import InputMediaAudio, InputMediaPhoto, InputMediaVideo

from src.config import API_MAELYN, ctx
from src.helpers import (
    TelegramProgressBar,
    Tools,
    animate_proses,
)
from src.logs import logger


def chunk_media_group(media_list: list, chunk_size: int = 4) -> List[list]:
    media_chunks = []
    iterator = iter(media_list)
    while chunk := list(islice(iterator, chunk_size)):
        media_chunks.append(chunk)
    return media_chunks


async def spotdl_cmd(client, message, proses, arg, langs):

    if arg.split("/")[-2] != "track":
        return await proses.edit(
            langs("sosmedl").format(client.gagal, message.text.split()[0]),
            disable_web_page_preview=True,
        )
    url = await ctx.spotify_manager.track(arg)
    progress_bar = TelegramProgressBar(client, proses, langs("preparing"))
    results = await ctx.downloader_manager.search_youtube(url, limit=1)
    yt_search = results[0]
    result_data = await ctx.downloader_manager.download(
        yt_search.url, audio_only=True, progress_callback=progress_bar.update
    )
    file_path = result_data.downloaded_path
    thumb_path = result_data.thumbnail_path
    if not file_path or not os.path.exists(file_path):
        return await proses.edit(langs("file_not_found").format(client.gagal))
    duration = int(getattr(result_data, "duration", 0))
    title = getattr(result_data, "title", "N/A")
    try:
        await message.reply_audio(
            audio=file_path,
            title=title,
            thumb=thumb_path,
            duration=duration,
        )
        if file_path or os.path.exists(file_path):
            os.remove(file_path)
        return await proses.delete()
    except Exception as er:
        logger.error(f"Eror download spotify: {traceback.format_exc()}")
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def ytvideo_cmd(client, message, proses, arg, langs, audio_only=True):
    try:

        progress_bar = TelegramProgressBar(client, proses, langs("preparing"))

        result_data = await ctx.downloader_manager.download(
            arg, audio_only=audio_only, progress_callback=progress_bar.update
        )

        file_path = result_data.downloaded_path
        thumb_path = result_data.thumbnail_path

        if not file_path or not os.path.exists(file_path):
            return await proses.edit(langs("file_not_found").format(client.gagal))

        duration = int(getattr(result_data, "duration", 0))

        if audio_only:
            await message.reply_audio(
                file_path,
                thumb=thumb_path,
                duration=duration,
            )
        else:
            await message.reply_video(
                file_path,
                thumb=thumb_path,
                duration=duration,
            )

        if file_path and os.path.exists(file_path):
            os.remove(file_path)
        if thumb_path and os.path.exists(thumb_path) and thumb_path != file_path:
            os.remove(thumb_path)

        return await proses.delete()

    except Exception as er:
        logger.error(f"Error in ytvideo_cmd: {traceback.format_exc()}")
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def teledl_cmd(client, message, proses, link, langs):

    chat_id = message.chat.id

    logger.info(f"Chat ID: {chat_id}\nLink: {link}")
    if link.startswith(("https", "t.me")):
        if link.endswith("?single"):
            links = link.replace("?single", "")
            logger.info(f"Link Single: {links}")
            parts = links.split("/")
            if len(parts) == 7:
                chat = f"-100{parts[4]}"
                msg_id = int(parts[6])
            else:
                chat = parts[3]
                msg_id = int(parts[4])
            logger.info(f"Chat Single: {chat}")
            logger.info(f"Message ID Single: {msg_id}")
            try:
                await client.copy_media_group(message.chat.id, chat, msg_id)
                return await proses.delete()
            except Exception as e:
                logger.info(f"Chat Single: {chat}")
                logger.info(f"Message ID Single: {msg_id}")
                media_group = []
                chat = int(chat) if chat.startswith("-100") else chat
                mediaa = await client.get_messages(chat, int(msg_id))
                medias = await mediaa.get_media_group()
                for msg in medias:
                    if msg.photo:
                        media_group.append(
                            InputMediaPhoto(
                                media=await client.download_media(msg.photo.file_id),
                                caption=msg.caption,
                            )
                        )
                    elif msg.video:
                        media_group.append(
                            InputMediaVideo(
                                media=await client.download_media(msg.video.file_id),
                                caption=msg.caption,
                            )
                        )
                if media_group:
                    await client.send_media_group(message.chat.id, media_group)
                    return await proses.delete()

                return await proses.edit(langs("error").format(client.gagal, str(e)))
        if "?single" in link:
            link = link.replace("?single", "")
        if "/s/" in link:
            user, story_id = Tools.extract_story_link(link)
            story = await client.get_stories(user, story_id)
            await Tools.download_media(story, client, proses, message, True)
            return await proses.delete()
        if "?comment=" in link:
            link_parts = link.split("?comment=")
            msg_id = int(link_parts[0].split("/")[-1])
            tlinket = int(link_parts[1].split("/")[-1])
            chid = str(link.split("/")[-2])
            get_chat = await client.get_discussion_message(chid, msg_id)
            try:
                get_msg = await client.get_messages(get_chat.chat.id, tlinket)
                try:
                    await get_msg.copy(chat_id)
                    return await proses.delete()
                except ChatForwardsRestricted:
                    return await Tools.download_media(get_msg, client, proses, message)
            except Exception as e:
                return await proses.edit(langs("error").format(client.gagal, str(e)))
        if "t.me/c/" in link:
            print("Link private")
            parts = link.split("/")
            if len(parts) == 7:
                get_chat = f"-100{parts[4]}"
                msg_id = int(parts[6])
            else:
                get_chat = f"-100{parts[4]}"
                msg_id = int(parts[5])
            logger.info(f"Chat: {get_chat}")
            logger.info(f"Msg ID: {msg_id}")
            try:
                get_msg = await client.get_messages(get_chat, msg_id)
                try:
                    await get_msg.copy(chat_id)
                    return await proses.delete()
                except ChatForwardsRestricted:
                    return await Tools.download_media(get_msg, client, proses, message)
            except Exception as e:
                return await proses.edit(langs("error").format(client.gagal, str(e)))
        else:
            parts = link.split("/")
            if len(parts) == 6:
                get_chat = parts[3]
                msg_id = int(parts[5])
            else:
                get_chat = parts[3]
                msg_id = int(parts[4])
            try:
                get_msg = await client.get_messages(get_chat, msg_id)
                await get_msg.copy(chat_id)
                return await proses.delete()
            except ChatForwardsRestricted:
                return await Tools.download_media(get_msg, client, proses, message)
            except Exception as e:
                return await proses.edit(langs("error").format(client.gagal, str(e)))

    else:
        return await proses.edit(langs("give_url_telegram").format(client.gagal))


async def instadl_cmd(client, message, proses, arg, langs):

    err = ""
    foto, video = 0, 0

    try:
        url = f"https://api.maelyn.sbs/api/instagram?url={arg}&apikey={API_MAELYN}"
        response = await Tools.fetch.get(url)

        if response.status_code != 200:
            return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

        data = response.json()
        results = data.get("result", [])

        if not results:
            return await proses.edit(langs("file_not_found").format(client.gagal))

        media_group = []

        for item in results:
            download_url = item.get("download_link")
            if not download_url:
                continue
            media_type = await Tools.get_media_type(download_url)
            if media_type == "photo":
                media = await Tools.get_media_data(download_url, "jpg")
                media_group.append(InputMediaPhoto(media=media))
                foto += 1
            else:
                media = await Tools.get_media_data(download_url, "mp4")
                media_group.append(InputMediaVideo(media=media))
                video += 1

        if not media_group:
            return await proses.edit(langs("file_not_found").format(client.gagal))

        media_chunks = chunk_media_group(media_group)
        await proses.delete()

        for i, chunk in enumerate(media_chunks, 1):
            try:
                await client.send_media_group(chat_id=message.chat.id, media=chunk)
            except Exception as chunk_error:
                err += langs("error").format(client.gagal, f"{i}: {str(chunk_error)}\n")

        return await proses.edit(langs("metai_results").format(client.sukses, len(media_group), foto, video, err))

    except Exception as er:
        logger.error(f"instadl: {traceback.format_exc()}")
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def ttdl_cmd(client, message, proses, arg, langs):

    url = f"https://api.maelyn.sbs/api/tiktok/download?url={arg}&apikey={API_MAELYN}"

    foto, video, audio = 0, 0, 0
    err = ""
    media_group = []
    audio_group = []
    try:
        response = await Tools.fetch.get(url)
        if response.status_code != 200:
            return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

        data = response.json()
        if not data.get("result"):
            return await proses.edit(langs("file_not_found").format(client.gagal))

        if data["result"].get("video"):
            result_video = data["result"]["video"]
            url_video = result_video["nwm_url_hq"]
            media_data = await Tools.get_media_data(url_video, "mp4")
            media_group.append(InputMediaVideo(media=media_data))
            video += 1
        if data["result"].get("image_data"):
            result_photo = data["result"]["image_data"]
            url_photo = result_photo["no_watermark_image_list"]
            for uri in url_photo:
                media_data = await Tools.get_media_data(uri, "jpg")
                media_group.append(InputMediaPhoto(media=media_data))
                foto += 1
        if data["result"].get("music"):
            result_audio = data["result"]["music"]
            url_audio = result_audio["url"]
            title_audio = result_audio["title"]
            media_audio = await Tools.get_media_data(url_audio, "mp3")
            audio_group.append(InputMediaAudio(media=media_audio))
            audio += 1
        if not media_group and not audio_group:
            return await proses.edit(langs("file_not_found").format(client.gagal))

        media_chunks = chunk_media_group(media_group)
        await proses.delete()

        for i, chunk in enumerate(media_chunks, 1):
            try:
                await client.send_media_group(chat_id=message.chat.id, media=chunk)
            except Exception as chunk_error:
                err += langs("error").format(client.gagal, f"{i}: {str(chunk_error)}\n")
        if audio_group:
            for i, song in enumerate(audio_group, 1):
                try:
                    await client.send_audio(
                        chat_id=message.chat.id,
                        audio=song.media,
                        title=title_audio,
                    )
                except Exception as e:
                    err += langs("error").format(client.gagal, f"{i}: {str(e)}\n")
        return await proses.edit(
            langs("ttdl_result").format(client.sukses, len(media_group), foto, video, audio, err),
        )

    except Exception as er:
        logger.error(f"ttdl: {traceback.format_exc()}")
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def twitter_cmd(client, message, proses, arg, langs):

    foto, video = 0, 0
    err = ""

    try:
        url = f"https://api.maelyn.sbs/api/x?url={arg}&apikey={API_MAELYN}"
        response = await Tools.fetch.get(url)

        if response.status_code != 200:
            return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

        data = response.json()
        result = data.get("result", {})
        medias = result.get("medias", [])

        if not medias:
            return await proses.edit(langs("file_not_found").format(client.gagal))

        media_group = []

        for item in medias:
            if item.get("extension") == "jpg":
                media = await Tools.get_media_data(item["url"], "jpg")
                media_group.append(InputMediaPhoto(media=media))
                foto += 1

        first_mp4 = next((i for i in medias if i.get("extension") == "mp4"), None)
        if first_mp4:
            media = await Tools.get_media_data(first_mp4["url"], "mp4")
            media_group.append(InputMediaVideo(media=media))
            video += 1

        if not media_group:
            return await proses.edit(langs("file_not_found").format(client.gagal))

        media_chunks = chunk_media_group(media_group)
        await proses.delete()

        for i, chunk in enumerate(media_chunks, 1):
            try:
                await client.send_media_group(chat_id=message.chat.id, media=chunk)
            except Exception as chunk_error:
                err += langs("error").format(client.gagal, f"{i}: {str(chunk_error)}\n")

        return await proses.edit(langs("metai_results").format(client.sukses, len(media_group), foto, video, err))

    except Exception as er:
        logger.error(f"twdl: {traceback.format_exc()}")
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def pindl_cmd(client, message, proses, arg, langs):

    data_json = {"url": arg}
    url = "https://api.siputzx.my.id/api/d/pinterest"
    response = await Tools.fetch.post(url, json=data_json)

    if response.status_code != 200:
        return await proses.edit(langs("error_status").format(client.gagal, response.status_code))
    data = response.json()
    result = data["data"]["media_urls"][0]
    quality = result["quality"]
    if quality == "original":
        if result["type"] == "image":
            await message.reply_photo(result["url"], caption=data["data"]["title"] or "")
        elif result["type"] == "video/mp4":
            await message.reply_video(result["video"], caption=data["data"]["title"] or "")
    else:
        await message.edit_or_reply(langs("file_not_found").format(client.gagal))

    return await proses.delete()


async def thread_cmd(client, message, proses, arg, langs):

    foto, video = 0, 0
    err = ""

    try:
        url = f"https://api.maelyn.sbs/api/threads?url={arg}&apikey={API_MAELYN}"
        response = await Tools.fetch.get(url)

        if response.status_code != 200:
            return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

        data = response.json()
        result = data.get("result", {})

        if not result:
            return await proses.edit(langs("file_not_found").format(client.gagal))

        photo_url = result.get("image_urls")
        video_url = result.get("video_urls")
        media_group = []
        if len(photo_url) != 0:
            for item in photo_url:
                media = await Tools.get_media_data(item, "jpg")
                media_group.append(InputMediaPhoto(media=media))
                foto += 1

        if len(video_url) != 0:
            for item in video_url:
                media = await Tools.get_media_data(item["download_url"], "mp4")
                media_group.append(InputMediaVideo(media=media))
                video += 1

        if not media_group:
            return await proses.edit(langs("file_not_found").format(client.gagal))

        media_chunks = chunk_media_group(media_group)
        await proses.delete()

        for i, chunk in enumerate(media_chunks, 1):
            try:
                await client.send_media_group(chat_id=message.chat.id, media=chunk)
            except Exception as chunk_error:
                err += langs("error").format(client.gagal, f"{i}: {str(chunk_error)}\n")

        return await proses.edit(langs("metai_results").format(client.sukses, len(media_group), foto, video, err))

    except Exception as er:
        logger.error(f"twdl: {traceback.format_exc()}")
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def downloader_cmd(client, message, langs):
    proses = await animate_proses(message, client.proses, langs)

    reply = message.reply_to_message
    if reply:
        if message.chat.type in [enums.ChatType.PRIVATE, enums.ChatType.BOT]:
            get_msg = await client.get_messages(message.chat.id, reply.id)
            if get_msg.text:
                return await proses.delete()
            await message.delete()
            return await Tools.download_media(get_msg, client, proses, message, is_reply=True)
    else:
        arg = client.get_text(message)
        if not arg:
            return await proses.edit(
                langs("sosmedl").format(client.gagal, message.text.split()[0]),
            )

        args = arg.split()
        yt_audio_only = True
        clean_arg = arg

        if len(args) > 1:
            if "-v" in args:
                yt_audio_only = False
                args = [a for a in args if a != "-v"]
                clean_arg = " ".join(args)
            else:
                clean_arg = args[0]

        if not clean_arg.startswith("https"):
            return await proses.edit(langs("sosmedl").format(client.gagal, message.text.split()[0]))

        try:
            # INSTAGRAM
            if "instagram.com" in clean_arg:
                return await instadl_cmd(client, message, proses, clean_arg, langs)

            # PINTEREST
            elif "pin.it" in clean_arg:
                return await pindl_cmd(client, message, proses, clean_arg, langs)

            # TWITTER
            elif "x.com" in clean_arg or "twitter.com" in clean_arg:
                return await twitter_cmd(client, message, proses, clean_arg, langs)

            # TELEGRAM
            elif "t.me" in clean_arg:
                return await teledl_cmd(client, message, proses, clean_arg, langs)

            # TIKTOK
            elif "tiktok.com" in clean_arg or "vt.tiktok.com" in clean_arg:
                return await ttdl_cmd(client, message, proses, clean_arg, langs)

            # SPOTIFY
            elif "spotify.com" in clean_arg:
                return await spotdl_cmd(client, message, proses, clean_arg, langs)

            # YOUTUBE - Kirim parameter audio_only ke ytvideo_cmd
            elif "youtube.com" in clean_arg or "youtu.be" in clean_arg:
                return await ytvideo_cmd(client, message, proses, clean_arg, langs, audio_only=yt_audio_only)

            elif "threads.com" in clean_arg or "threads" in clean_arg:
                return await thread_cmd(client, message, proses, clean_arg, langs)

        except Exception as er:
            logger.error(f"sosmeddl: {traceback.format_exc()}")
            return await proses.edit(langs("error").format(client.gagal, str(er)))
