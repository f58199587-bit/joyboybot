import os
import traceback

from pyrogram import types

from src.helpers import Quotly, VideoFX, animate_proses
from src.logs import logger

from .sosmed_command import chunk_media_group

videofx_helper = VideoFX()


async def splitvd_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    try:
        media_group = []
        err = ""

        reply = message.reply_to_message
        if not reply or not reply.video:
            return await proses.edit(langs("reply_video").format(client.gagal))
        if len(message.command) < 2:
            return await proses.edit(langs("vidsplit_value").format(client.gagal, message.text.split()[0]))
        try:
            durs = int(message.command[1])
        except ValueError:
            return await proses.edit(langs("give_seconds").format(client.gagal))

        media_path = await reply.download()

        async with client.temp_dir() as output_path:
            media_output = await videofx_helper.split_video(media_path, output_path, durs)
            if not media_output:
                return await proses.edit(langs("error_status").format(client.gagal, media_output))

            for vid in media_output:
                _, f_name = os.path.split(vid)
                media_group.append(types.InputMediaVideo(media=vid, caption=f_name))

            if not media_group:
                return await proses.edit(langs("error_status").format(client.gagal, media_group))

            media_chunks = chunk_media_group(media_group)
            await proses.delete()

            for i, chunk in enumerate(media_chunks, 1):
                try:
                    await client.send_media_group(chat_id=message.chat.id, media=chunk)
                except Exception as chunk_error:
                    err += langs("error").format(client.gagal, f"{i}: {str(chunk_error)}\n")
            client._safe_rmtree("downloads")
            return await message.edit_or_reply(langs("vidsplit_sukses").format(client.sukses, len(media_group), err))

    except Exception as er:
        logger.error(f"splitvid: {traceback.format_exc()}")
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def vidstick_cmd(client, message, langs):

    if not message.reply_to_message:
        return await message.edit_or_reply(langs("vidstick_format").format(client.gagal, message.text.split()[0]))

    text = await Quotly.t_or_c(message.reply_to_message)

    pros = await message.edit_or_reply(langs("proses_msg").format(client.proses))

    try:
        async with client.temp_dir() as output_dir:
            output_path = os.path.join(output_dir, f"{client.me.id}.mp4")
            sticker_path = os.path.join(output_dir, f"{client.me.id}.webm")

            await videofx_helper.text_to_video(text, output_path)
            await videofx_helper.video_to_sticker(output_path, sticker_path)
            await message.reply_sticker(sticker_path)

            return await pros.delete()

    except Exception as e:
        logger.error(traceback.format_exc())
        return await pros.edit(langs("error").format(client.gagal, str(e)))


async def vidgif_cmd(client, message, langs):

    reply = message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    if not reply or not reply.video:
        return await proses.edit(langs("reply_video").format(client.gagal))

    try:
        media_path = await reply.download()
        async with client.temp_dir() as output_dir:
            media_output = await videofx_helper.video_to_gif(
                media_path, os.path.join(output_dir, f"{client.me.id}.gif")
            )
            if not media_output:
                return await proses.edit(langs("error").format(client.gagal, media_output))
            await message.reply_animation(media_output)
            client._safe_rmtree("downloads")
            return await proses.delete()
    except Exception as err:
        return await proses.edit(langs("error").format(client.gagal, str(err)))


async def add_text_vid_cmd(client, message, langs):

    reply = message.reply_to_message

    proses = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        return await proses.edit(langs("vid_addtext").format(client.gagal, message.text.split()[0]))
    if not reply or not reply.video:
        return await proses.edit(langs("reply_video").format(client.gagal))
    text = message.text.split()[1]
    try:
        media_path = await reply.download()
        async with client.temp_dir() as output_dir:
            path_dir = os.path.join(output_dir, f"{client.me.id}.mp4")
            upper_text, lower_text = (text.split(";", 1) + [""])[:2]
            media_output = await videofx_helper.add_text_to_video(media_path, path_dir, upper_text, lower_text)
            if not media_output:
                return await proses.edit(langs("error_status").format(client.gagal, media_output))
            await message.reply_video(media_output)
            client._safe_rmtree("downloads")
            return await proses.delete()
    except Exception as err:
        return await proses.edit(langs("error").format(client.gagal, str(err)))


async def trim_video_cmd(client, message, langs):

    reply = message.reply_to_message

    proses = await animate_proses(message, client.proses, langs)

    if len(message.command) < 2:
        return await proses.edit(langs("vid_trim_format").format(client.gagal, message.text.split()[0]))
    if not reply or not reply.video:
        return await proses.edit(langs("reply_video").format(client.gagal))
    text = message.text.split()[1]
    try:
        media_path = await reply.download()
        async with client.temp_dir() as output_dir:
            path_dir = os.path.join(output_dir, f"{client.me.id}.mp4")
            start_time, end_time = (text.split(";", 1) + [""])[:2]
            media_output = await videofx_helper.trim_video(media_path, path_dir, start_time, end_time)
            if not media_output:
                return await proses.edit(langs("error_status").format(client.gagal, media_output))
            await message.reply_video(media_output)
            client._safe_rmtree("downloads")
            return await proses.delete()
    except Exception as err:
        return await proses.edit(langs("error").format(client.gagal, str(err)))


async def video_speed_cmd(client, message, langs):

    reply = message.reply_to_message

    proses = await animate_proses(message, client.proses, langs)

    if len(message.command) < 2:
        return await proses.edit(langs("vid_speed_format").format(client.gagal, message.text.split()[0]))
    if not reply or not reply.video:
        return await proses.edit(langs("reply_video").format(client.gagal))
    try:
        speed = int(message.command[1])
    except ValueError:
        return await proses.edit(langs("give_seconds").format(client.gagal))
    try:
        media_path = await reply.download()
        async with client.temp_dir() as output_dir:
            path_dir = os.path.join(output_dir, f"{client.me.id}.mp4")
            media_output = await videofx_helper.change_speed(media_path, path_dir, speed)
            if not media_output:
                return await proses.edit(langs("error_status").format(client.gagal, media_output))
            await message.reply_video(media_output)
            client._safe_rmtree("downloads")
            return await proses.delete()
    except Exception as err:
        return await proses.edit(langs("error").format(client.gagal, str(err)))
