import asyncio
import base64
import io
import json
import os
import random
import subprocess
import traceback
import uuid
from io import BytesIO

import googletrans
import requests
import speech_recognition as sr
from bs4 import BeautifulSoup
from pyrogram import types
from pyrogram.enums import ChatType, MessageMediaType
from pyrogram.errors import StickersetInvalid
from pyrogram.raw.functions.messages import GetStickerSet, SendMedia, UploadMedia
from pyrogram.raw.functions.stickers import AddStickerToSet, CreateStickerSet
from pyrogram.raw.types import (
    InputPeerSelf,
    DocumentAttributeFilename,
    InputDocument,
    InputMediaUploadedDocument,
    InputStickerSetItem,
    InputStickerSetShortName,
)

from src.config import API_BOTCAHX, API_MAELYN, SUDO_OWNERS, URL_LOGO, LOG_BACKUP, ctx
from src.helpers import (
    HTML,
    ApiImage,
    ImageManipulator,
    Quotly,
    TextToSpeech,
    Tools,
    animate_proses,
)
from src.logs import logger

imageman_helper = ImageManipulator()


async def download_website(url, langs):
    try:
        response = await Tools.fetch.get(url)
        if response.status_code == 200:
            return response.text
        else:
            return langs("error_status").format("<emoji id=5260342697075416641>❌</emoji>", response.status_code)

    except Exception as e:
        return langs("error").format("<emoji id=5260342697075416641>❌</emoji>", str(e))


async def edit_image_func(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    reply = message.reply_to_message
    command = message.command[0]

    if not reply:
        return await proses.edit(langs("reply_photo").format(client.gagal))
    if reply and not reply.photo:
        return await proses.edit(langs("reply_photo").format(client.gagal))
    try:
        if command == "rbg":
            media_path = await reply.download()
            url_upload = await Tools.maelyn_upload(media_path)
            url = f"https://api.botcahx.eu.org/api/tools/removebg?url={url_upload}&apikey={API_BOTCAHX}"
            response = await Tools.fetch.get(url)
            if response.status_code != 200:
                return await proses.edit(langs("error_status").format(client.gagal, response.status_code))
            output = response.json()
            if not output.get("url"):
                return await proses.edit(langs("error_status").format(client.gagal, response.status_code))
            await message.reply_photo(output.get("url"))
            return await proses.delete()
        elif command in ["grayscale", "sepia", "invert", "blur", "sharpen", "hell"]:
            media_path = await reply.download(in_memory=True)
            bahan = await imageman_helper.apply_filter(media_path.getvalue(), command.strip().lower())
            output = io.BytesIO(bahan)
            output.name = f"{command.strip().lower()}.png"
            await message.reply_photo(output)
            return await proses.delete()
        elif command == "deefry":
            media_path = await reply.download(in_memory=True)
            bahan = await imageman_helper.deepfry(media_path.getvalue())
            output = io.BytesIO(bahan)
            output.name = f"{command.strip().lower()}.png"
            await message.reply_photo(output)
            return await proses.delete()
    except Exception as er:
        logger.error(traceback.format_exc())
        return await proses.edit(langs("error").format(client.gagal, str(er)))


async def waifu_cmd(client, message, langs):

    message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    if message.command[0] == "wall":
        photo = await ApiImage.wall(client)
        try:
            await photo.copy(message.chat.id, reply_to_message_id=message.id)
            return await proses.delete()
        except Exception as error:
            return await proses.edit(langs("error").format(client.gagal, str(error)))
    elif message.command[0] == "waifu":
        photo = ApiImage.waifu()
        try:
            await message.reply_photo(photo)
            return await proses.delete()
        except Exception as error:
            return await proses.edit(langs("error").format(client.gagal, str(error)))


async def pic_cmd(client, message, langs):

    prompt = client.get_text(message)
    proses = await animate_proses(message, client.proses, langs)
    await asyncio.sleep(2)
    if not prompt:
        return await proses.edit(langs("give_prompt").format(client.gagal))
    x = await client.get_inline_bot_results("@pic", prompt)
    await proses.delete()
    get_media = []
    message_to_delete = []
    for X in range(5):
        try:
            saved = await client.send_inline_bot_result(client.me.id, x.query_id, x.results[random.randrange(30)].id)
            saved = await client.get_messages(client.me.id, int(saved.updates[1].message.id), replies=0)
            get_media.append(types.InputMediaPhoto(saved.photo.file_id))
            message_to_delete.append(saved.id)
        except Exception as er:
            return await proses.edit(langs("error").format(client.gagal, str(er)))
    await client.send_media_group(
        message.chat.id,
        get_media,
        reply_to_message_id=message.id,
    )
    return await client.delete_messages("me", message_to_delete)


async def gif_cmd(client, message, langs):

    prompt = client.get_text(message)
    proses = await animate_proses(message, client.proses, langs)
    await asyncio.sleep(2)
    if not prompt:
        return await proses.edit(langs("give_prompt").format(client.gagal))
    x = await client.get_inline_bot_results(message.command[0], prompt)
    await proses.delete()
    try:
        saved = await client.send_inline_bot_result(client.me.id, x.query_id, x.results[random.randrange(30)].id)
    except Exception as er:
        await proses.edit(langs("error").format(client.gagal, str(er)))
    saved = await client.get_messages(client.me.id, int(saved.updates[1].message.id), replies=0)
    await saved.delete()
    return await client.send_animation(message.chat.id, saved.animation.file_id, reply_to_message_id=message.id)


async def toimg_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    reply = message.reply_to_message
    try:
        file_io = await Tools.dl_pic(client, reply)
        file_io.name = "sticker.png"
        await message.reply_photo(file_io)
        return await proses.delete()
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def tosticker_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    reply = message.reply_to_message

    try:
        if not reply:
            return await proses.edit(langs("reply_photo").format(client.gagal))
        if reply and reply.photo:
            sticker = await client.download_media(
                message.reply_to_message.photo.file_id,
                f"sticker_{message.from_user.id}.webp",
            )
            await message.reply_sticker(sticker)
            os.remove(sticker)
            return await proses.delete()
        elif reply and (reply.text or reply.caption):

            bahan = await imageman_helper.create_text_sticker(reply.text or reply.caption)
            output = io.BytesIO(bahan)
            output.name = "tostick.webp"
            await message.reply_sticker(output)
            return await proses.delete()
        else:
            return await proses.edit(langs("reply_photo").format(client.gagal))
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def togif_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if not message.reply_to_message.sticker:
        return await proses.edit(langs("reply_stickers").format(client.gagal))
    file = await client.download_media(
        message.reply_to_message,
        f"gift_{message.from_user.id}.mp4",
    )
    try:
        await client.send_animation(message.chat.id, file, reply_to_message_id=message.id)
        os.remove(file)
        return await proses.delete()
    except Exception as error:
        return await proses.edit(langs("error").format(client.gagal, str(error)))


async def toaudio_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    replied = message.reply_to_message
    if not replied:
        return await proses.edit(langs("reply_video").format(client.gagal))
    if replied.media == MessageMediaType.VIDEO:
        file = await client.download_media(
            message=replied,
            file_name=f"toaudio_{replied.id}",
        )
        out_file = f"{file}.mp3"
        try:
            cmd = f"ffmpeg -i {file} -q:a 0 -map a {out_file}"
            await Tools.run_cmd(cmd)
            await proses.edit(langs("sending_media").format(client.proses, "audio"))
            await client.send_voice(
                message.chat.id,
                voice=out_file,
                reply_to_message_id=message.id,
            )
            os.remove(file)
            return await proses.delete()
        except Exception as error:
            await proses.edit(langs("error").format(client.gagal, str(error)))
    else:
        return await proses.edit(langs("reply_video").format(client.gagal))


async def img2text_cmd(client, message, langs):

    prs = await animate_proses(message, client.proses, langs)
    reply = message.reply_to_message
    if not reply:
        return await prs.edit(langs("reply_photo").format(client.gagal))
    if reply and not reply.photo:
        return await prs.edit(langs("reply_photo").format(client.gagal))
    media_path = await reply.download()
    arg = await Tools.maelyn_upload(media_path)
    url = f"https://api.maelyn.sbs/api/img2txt/prompt?url={arg}&apikey={API_MAELYN}"
    respon = await Tools.fetch.get(url)
    if respon.status_code != 200:
        return await prs.edit(langs("error_status").format(client.gagal, respon.status_code))
    data = respon.json().get("result")
    if not data:
        return await prs.edit(langs("error_status").format(client.gagal, respon.status_code))
    try:
        return await prs.edit(
            langs("media_to_text").format(client.sukses, reply.link, data),
            disable_web_page_preview=True,
        )
    except Exception as er:
        return await prs.edit(langs("error").format(client.gagal, str(er)))


async def mmf_cmd(client, message, langs):

    reply = message.reply_to_message

    if not reply:
        return await message.edit_or_reply(
            langs("reply_stickers").format(client.gagal),
        )

    if not reply.sticker:
        return await message.edit_or_reply(langs("reply_stickers").format(client.gagal))

    if reply.sticker.is_animated or reply.sticker.is_video:
        return await message.edit_or_reply(langs("sticker_webp_only").format(client.gagal))

    if len(message.command) < 2:
        return await message.edit_or_reply(langs("valid_mmf").format(client.gagal, message.text.split()[0]))

    text = client.get_text(message)
    upper_text, lower_text = (text.split(";", 1) + [""])[:2]

    pros = await message.edit_or_reply(langs("proses_msg").format(client.proses))

    try:
        file_path = await reply.download(in_memory=True)
        result = await imageman_helper.create_meme(file_path.getvalue(), upper_text, lower_text)

        output = io.BytesIO(result)
        output.name = "mmf.webp"
        await message.reply_sticker(output)
        return await pros.delete()
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))


def run_curl(cmd):
    process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return process.stdout.decode().strip(), process.stderr.decode().strip()


async def qrcode_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if len(message.command) < 2:
        return await proses.edit(langs("valid_command").format(client.gagal))
    query = message.command[1]
    reply = message.reply_to_message or message

    if query == "gen":
        if not reply or reply and not reply.text:
            return await proses.edit(langs("give_prompt").format(client.gagal))
        text = reply.text or reply.caption
        data = Tools.qr_gen(text) if reply else Tools.qr_gen(message.text.split(None, 2)[2])
        try:
            QRcode = (
                requests.post(
                    "https://api.qrcode-monkey.com//qr/custom",
                    json=data,
                )
                .json()["imageUrl"]
                .replace("//api", "https://api")
            )
            await client.send_photo(message.chat.id, QRcode, reply_to_message_id=reply.id)
            return await proses.delete()
        except Exception as error:
            return await proses.edit(langs("error").format(client.gagal, str(error)))

    elif query == "read":
        if not (reply and reply.media and (reply.photo or reply.sticker)):
            await proses.edit(langs("reply_qrcode").format(client.gagal))
            return
        if not os.path.isdir("downloads/"):
            os.makedirs("downloads/")
        down_load = await client.download_media(message=reply, file_name="downloads/")
        cmd = [
            "curl",
            "-X",
            "POST",
            "-F",
            "f=@" + down_load + "",
            "https://zxing.org/w/decode",
        ]
        stdout, stderr = await asyncio.to_thread(run_curl, cmd)
        os.remove(down_load)
        if not (stdout or stderr):
            await proses.edit(langs("error").format(client.gagal, stderr))
            return
        try:
            soup = BeautifulSoup(stdout, "html.parser")
            qr_contents = soup.find_all("pre")[0].text
        except IndexError:
            await proses.edit(langs("error").format(client.gagal, stderr))
            return
        return await proses.edit(langs("result_text").format(client.sukses, qr_contents))
    else:
        return await proses.edit(langs("give_prompt").format(client.gagal))


async def consu(dok):
    try:
        with open(dok, "rb") as file:
            data_bytes = file.read()
        json_data = json.loads(data_bytes)
        image_data_base64 = json_data.get("image")
        if not image_data_base64:
            raise ValueError("Tidak ada data gambar dalam JSON")
        image_data = base64.b64decode(image_data_base64)
        image_io = io.BytesIO(image_data)
        image_io.name = "Quotly.webp"
        return image_io
    except Exception as e:
        raise e


async def qcolor_cmd(client, message, langs):
    colors = langs("quotly_color").format(client.sukses)
    text_color = "<blockquote expandable>"
    for color in Quotly.colors:
        text_color += f"• <code>{color.lower()}</code>\n"
    text_color += "</blockquote>"
    return await message.edit_or_reply(colors + text_color)


async def iqc_cmd(client, message, langs):

    prompt = client.get_text(message)

    if not prompt:
        return await message.edit_or_reply(
            langs("give_prompt").format(client.gagal),
        )
    proses = await animate_proses(message, client.proses, langs)
    clean_prompt = HTML.clean_text(prompt)
    url = f"https://api.botcahx.eu.org/api/maker/iqc?text={clean_prompt}&apikey={API_BOTCAHX}"
    try:
        response = await Tools.fetch.get(url)
        if response.status_code != 200:
            return await proses.edit(langs("error_status").format(client.gagal, response.status_code))
        result = response.json()
        if not result:
            return await proses.edit(langs("error_status").format(client.gagal, response.status_code))
        img = result.get("result")
        await proses.delete()
        return await message.reply_photo(img)
    except Exception as err:
        return await proses.edit(langs("error_status").format(client.gagal, str(err)))


async def qoutly_cmd(client, message, langs):

    if not message.reply_to_message:
        return await message.edit_or_reply(langs("reply_needed").format(client.gagal))

    pros = await animate_proses(message, client.proses, langs)
    reply_msg = message.reply_to_message

    cmd = message.command[1:].copy()

    q_type = "quote"
    if "-s" in cmd:
        q_type = "stories"
        cmd.remove("-s")

    def get_color(index=0):
        return cmd[index] if len(cmd) > index else random.choice(Quotly.colors)

    try:

        if not cmd:
            payload = {
                "type": q_type,
                "format": "png",
                "backgroundColor": get_color(),
                "messages": [],
            }
            sid, title, name, photo = await Quotly.forward_info(reply_msg)
            messages_json = {
                "entities": Tools.get_msg_entities(reply_msg),
                "avatar": True,
                "emojiBrand": "apple",
                "from": {
                    "id": sid,
                    "title": title,
                    "name": name,
                    "photo": {"big_file_id": photo},
                    "emoji_status": await Quotly.get_emoji(reply_msg),
                },
                "text": await Quotly.t_or_c(reply_msg),
                "replyMessage": {},
            }
            payload["messages"].append(messages_json)
        elif cmd[0].startswith("@"):
            emoji_status = None
            color = get_color(1)
            include_reply = len(cmd) > 2 and cmd[2] == "-r"
            payload = {
                "type": q_type,
                "format": "png",
                "backgroundColor": color,
                "messages": [],
            }
            username = cmd[0]
            user = await client.get_chat(username)
            if user.id in SUDO_OWNERS:
                return await pros.edit(langs("go_heal").format(client.gagal))
            fake_msg = user
            if getattr(fake_msg, "first_name"):
                name = first_name = fake_msg.first_name
                if fake_msg.last_name:
                    last_name = fake_msg.last_name
                    name = f"{first_name} {last_name}"
                get_users = await client.get_users(username)
                emoji_status = 0 if not getattr(get_users, "emoji_status") else get_users.emoji_status.custom_emoji_id
            else:
                name = fake_msg.title
                emoji_status = 0
            photo = URL_LOGO if not getattr(fake_msg, "photo") else fake_msg.photo.big_file_id

            if include_reply:
                replied = reply_msg.reply_to_message
                reply_message = Quotly.parse_reply_info(replied)
            else:
                reply_message = {}

            messages_json = {
                "entities": Tools.get_msg_entities(reply_msg),
                "avatar": True,
                "from": {
                    "id": fake_msg.id,
                    "title": name,
                    "name": name,
                    "photo": {"big_file_id": photo},
                    "emoji_status": emoji_status,
                },
                "text": await Quotly.t_or_c(reply_msg),
                "replyMessage": reply_message,
            }

            payload["messages"].append(messages_json)
        elif cmd[0].startswith("-r"):
            replied = reply_msg.reply_to_message
            reply_message = Quotly.parse_reply_info(replied)
            payload = {
                "type": q_type,
                "format": "png",
                "backgroundColor": get_color(1),
                "messages": [],
            }
            sid, title, name, photo = await Quotly.forward_info(reply_msg)
            messages_json = {
                "entities": Tools.get_msg_entities(reply_msg),
                "avatar": True,
                "from": {
                    "id": sid,
                    "title": title,
                    "name": name,
                    "photo": {"big_file_id": photo},
                    "emoji_status": await Quotly.get_emoji(reply_msg),
                },
                "text": await Quotly.t_or_c(reply_msg),
                "replyMessage": reply_message,
            }
            payload["messages"].append(messages_json)
        elif cmd[0].isdigit():
            payload = {
                "type": q_type,
                "format": "png",
                "backgroundColor": get_color(1),
                "messages": [],
                "scale": 2,
            }
            sid, title, name, photo = await Quotly.forward_info(reply_msg)
            messages_json = {
                "entities": Tools.get_msg_entities(reply_msg),
                "avatar": True,
                "from": {
                    "id": sid,
                    "title": title,
                    "name": name,
                    "photo": {"big_file_id": photo},
                    "emoji_status": await Quotly.get_emoji(reply_msg),
                },
                "text": await Quotly.t_or_c(reply_msg),
                "replyMessage": {},
            }
            payload["messages"].append(messages_json)
            count = int(cmd[0])
            if count > 10:
                return await pros.edit(langs("max_quotly_msg").format(client.gagal))
            async for msg in client.get_chat_history(reply_msg.chat.id, limit=count, offset_id=reply_msg.id):
                sid, title, name, photo = await Quotly.forward_info(msg)
                messages_json = {
                    "entities": Tools.get_msg_entities(msg),
                    "avatar": True,
                    "from": {
                        "id": sid,
                        "title": title,
                        "name": name,
                        "photo": {"big_file_id": photo},
                        "emoji_status": await Quotly.get_emoji(msg),
                    },
                    "text": await Quotly.t_or_c(msg),
                    "replyMessage": {},
                }
                payload["messages"].append(messages_json)
            payload["messages"].reverse()
        else:
            payload = {
                "type": q_type,
                "format": "png",
                "backgroundColor": cmd[0],
                "messages": [],
            }
            sid, title, name, photo = await Quotly.forward_info(reply_msg)
            messages_json = {
                "entities": Tools.get_msg_entities(reply_msg),
                "avatar": True,
                "emojiBrand": "apple",
                "from": {
                    "id": sid,
                    "title": title,
                    "name": name,
                    "photo": {"big_file_id": photo},
                    "emoji_status": await Quotly.get_emoji(reply_msg),
                },
                "text": await Quotly.t_or_c(reply_msg),
            }
            payload["messages"].append(messages_json)

        if reply_msg.media:
            file_path = None

            if reply_msg.voice:
                waveform = reply_msg.voice.waveform
                voice_json = {"waveform": list(waveform)}
                payload["messages"][-1]["voice"] = voice_json

            elif reply_msg.audio and reply_msg.audio.thumbs:
                try:
                    thumb_file_id = reply_msg.audio.thumbs[-1].file_id
                    file_path = await client.download_media(thumb_file_id)
                except Exception:
                    logger.error(traceback.format_exc())

            elif reply_msg.sticker and reply_msg.sticker.thumbs:
                try:
                    thumb_file_id = reply_msg.sticker.thumbs[-1].file_id
                    file_path = await client.download_media(thumb_file_id)
                except Exception:
                    logger.error(traceback.format_exc())

            elif reply_msg.video and reply_msg.video.thumbs:
                try:
                    thumb_file_id = reply_msg.video.thumbs[-1].file_id
                    file_path = await client.download_media(thumb_file_id)
                except Exception:
                    logger.error(traceback.format_exc())

            elif reply_msg.photo:
                try:
                    file_path = await client.download_media(reply_msg.photo.file_id)
                except Exception:
                    logger.error(traceback.format_exc())

            elif reply_msg.animation:
                file_path = await reply_msg.download()
                out_img = file_path + ".jpg"
                cmd_ffmpeg = f"ffmpeg -i '{file_path}' -ss 00:00:00 -vframes 1 '{out_img}' -y"
                try:
                    process = await asyncio.create_subprocess_shell(
                        cmd_ffmpeg, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
                    )
                    await process.communicate()

                    if os.path.exists(out_img):
                        if os.path.exists(file_path):
                            os.remove(file_path)
                        file_path = out_img
                except Exception as e:
                    logger.error(f"FFmpeg Error: {e}")

            if file_path and os.path.exists(file_path):
                media_url = await Tools.maelyn_upload(file_path)
                media_json = {"url": media_url}

                if payload["messages"]:
                    payload["messages"][-1]["media"] = media_json

                os.remove(file_path)

        hasil = await Quotly.quotly(payload)
        bio_sticker = BytesIO(hasil)
        bio_sticker.name = "biosticker.webp"
        await message.reply_sticker(bio_sticker)
        return await pros.delete()
    except Exception as e:
        logger.error(traceback.format_exc())
        return await pros.edit(langs("error").format(client.gagal, str(e)))



async def quotly_cmd2(client, message, langs):
    proses = await animate_proses(message, client.proses, langs)
    reply = message.reply_to_message

    if not reply:
        return await proses.edit(langs("reply_needed").format(client.gagal))

    cmd = message.command
    username = None
    color = random.choice(Quotly.colors)

    if len(cmd) > 1:
        if cmd[1].startswith("@"):
            username = cmd[1]
            if len(cmd) > 2:
                color = cmd[2]
        else:
            color = cmd[1]

    quote_text = await Quotly.t_or_c(reply)
    if not quote_text:
        return await proses.edit("Pesan yang dibalas tidak memiliki teks atau caption.")

    user = reply.from_user or reply.sender_chat or message.from_user or client.me

    if username:
        try:
            user = await client.get_users(username)
        except Exception as e:
            return await proses.edit(
                langs("error").format(client.gagal, str(e))
            )

    first_name = getattr(user, "first_name", None) or getattr(user, "title", None) or "Pengguna"
    last_name = getattr(user, "last_name", None) or ""
    full_name = f"{first_name} {last_name}".strip()

    pfp_bytes = None
    try:
        photo = getattr(user, "photo", None)
        if photo and getattr(photo, "big_file_id", None):
            pfp_io = await client.download_media(
                photo.big_file_id,
                in_memory=True,
            )
            if pfp_io:
                pfp_bytes = pfp_io.getvalue()

        if not pfp_bytes and getattr(user, "id", None):
            photos = [
                item async for item in client.get_chat_photos(user.id, limit=1)
            ]
            if photos:
                pfp_io = await client.download_media(
                    photos[0].file_id,
                    in_memory=True,
                )
                if pfp_io:
                    pfp_bytes = pfp_io.getvalue()
    except Exception:
        pfp_bytes = None

    backup_msg = None

    backup_msg = None

    try:
        bahan = await imageman_helper.create_quotly(
            quote_text,
            full_name,
            pfp_bytes,
            color=color,
        )

        output = io.BytesIO(bahan)
        output.name = "quote.webp"
        output.seek(0)

        owner = message.from_user or client.me
        if not owner or not getattr(owner, "id", None):
            return await proses.edit("Tidak dapat menentukan pemilik paket stiker.")

        bot_username = getattr(client.me, "username", None)
        if not bot_username:
            return await proses.edit("Akun userbot harus memiliki username Telegram.")

        packname = f"q_{owner.id}_by_{bot_username.lower()}"
        sticker_emoji = "💬"
        owner_peer = await client.resolve_peer(owner.id)

        # Cari userbot aktif yang memiliki akses ke LOG_BACKUP.
        backup_client = None
        backup_peer = None

        for user_id in ctx.session.get_list():
            candidate = ctx.session.get_session(user_id)
            if not candidate:
                continue

            try:
                backup_chat = await candidate.get_chat(LOG_BACKUP)
                backup_peer = await candidate.resolve_peer(backup_chat.id)
                backup_client = candidate
                break
            except Exception:
                continue

        if not backup_client:
            return await proses.edit(
                "Tidak ditemukan userbot aktif yang memiliki akses ke LOG_BACKUP."
            )

        # Upload dokumen quote menggunakan userbot yang memiliki akses.
        uploaded_file = await backup_client.save_file(output)
        media = await backup_client.invoke(
            SendMedia(
                peer=backup_peer,
                media=InputMediaUploadedDocument(
                    file=uploaded_file,
                    mime_type="image/webp",
                    attributes=[
                        DocumentAttributeFilename(file_name="quote.webp")
                    ],
                ),
                message=f"#Quote sticker by UserID -> {owner.id}",
                random_id=backup_client.rnd_id(),
            )
        )

        backup_msg = media.updates[-1].message

        # Upload ulang melalui akun pembuat paket agar file_reference valid.
        output.seek(0)
        sticker_upload = await client.save_file(output)

        sticker_media = await client.invoke(
            UploadMedia(
                peer=InputPeerSelf(),
                media=InputMediaUploadedDocument(
                    file=sticker_upload,
                    mime_type="image/webp",
                    attributes=[
                        DocumentAttributeFilename(file_name="quote.webp")
                    ],
                ),
            )
        )

        stkr_file = sticker_media.document

        sticker_item = InputStickerSetItem(
            document=InputDocument(
                id=stkr_file.id,
                access_hash=stkr_file.access_hash,
                file_reference=stkr_file.file_reference,
            ),
            emoji=sticker_emoji,
        )

        try:
            await client.invoke(
                GetStickerSet(
                    stickerset=InputStickerSetShortName(short_name=packname),
                    hash=0,
                )
            )
            pack_exists = True
        except StickersetInvalid:
            pack_exists = False

        if pack_exists:
            await client.invoke(
                AddStickerToSet(
                    stickerset=InputStickerSetShortName(short_name=packname),
                    sticker=sticker_item,
                )
            )
        else:
            await client.invoke(
                CreateStickerSet(
                    user_id=owner_peer,
                    title=f"{first_name} Quote Stickers",
                    short_name=packname,
                    stickers=[sticker_item],
                )
            )

        await proses.edit(
            "<b>Quote sticker berhasil disimpan!</b>\n"
            f"<a href='https://t.me/addstickers/{packname}'>Buka paket stiker</a>\n"
            f"Emoji: {sticker_emoji}"
        )

    except Exception as e:
        logger.error(traceback.format_exc())
        return await proses.edit(
            langs("error").format(client.gagal, str(e))
        )


async def textgen_cmd(client, message, langs):

    prs = await animate_proses(message, client.proses, langs)
    prompt = client.get_text(message)

    if not prompt:
        return await prs.edit(langs("give_prompt").format(client.gagal))
    url = f"https://api.maelyn.sbs/api/generator/prompt?q={prompt}&apikey={API_MAELYN}"
    respon = await Tools.fetch.get(url)
    if respon.status_code == 200:
        data = respon.json()["result"]
        if not data:
            return await prs.edit(langs("error_status").format(client.gagal, respon.status_code))
        try:
            return await prs.edit(f"`{data}`")
        except Exception as er:
            return await prs.edit(langs("error").format(client.gagal, er))
    else:
        return await prs.edit(langs("error_status").format(client.gagal, respon.status_code))


async def tiny_cmd(client, message, langs):

    reply = message.reply_to_message

    pros = await animate_proses(message, client.proses, langs)
    if not reply:
        return await pros.edit(langs("reply_stickers").format(client.gagal))
    if reply.sticker.is_animated or reply.sticker.is_video:
        return await pros.edit(langs("sticker_webp_only"))
    try:
        media_path = await reply.download(in_memory=True)
        bahan = await imageman_helper.resize(media_path.getvalue(), (200, 200), True)
        output = io.BytesIO(bahan)
        output.name = f"{client.me.id}_resize.webp"
        await message.reply_sticker(output)
        return await pros.delete()
    except Exception as err:
        return await pros.edit(langs("error").format(client.gagal, str(err)))


async def tr_cmd(client, message, langs):

    trans = googletrans.Translator()

    pros = await animate_proses(message, client.proses, langs)
    bhs = await client.get_translate()

    target_lang = bhs

    if message.reply_to_message:
        if len(message.command) == 2:
            txt = message.reply_to_message.text or message.reply_to_message.caption
            target_lang = message.command[1]
        elif len(message.command) == 1:
            txt = message.reply_to_message.text or message.reply_to_message.caption
        else:
            return await pros.edit(
                langs("invalid_tr_format").format(client.gagal, message.command[0]),
            )
    else:
        if len(message.command) >= 3:
            txt = message.command[1]
            target_lang = message.command[2]
        elif len(message.command) == 2:
            txt = message.command[1]
        else:
            return await pros.edit(
                langs("invalid_tr_format").format(client.gagal, message.command[0]),
            )

    if not txt or txt.strip() == "":
        return await pros.edit(langs("empty_text").format(client.gagal))

    try:
        trsl = await trans.translate(txt, target_lang)
        reply = langs("result_text").format(client.sukses, trsl.text)
        return await pros.edit(reply)
    except Exception as e:
        return await pros.edit(langs("error").format(client.gagal, str(e)))


async def lang_cmd(client, message, langs):

    try:
        bhs_list = "\n".join(f"- **{lang}**: `{code}`" for lang, code in Tools.kode_bahasa.items())
        return await message.edit_or_reply(f"{client.sukses}**Language codes:**\n\n{bhs_list}")

    except Exception as e:
        return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))


async def setlang_cmd(client, message, langs):

    pros = await message.edit_or_reply(langs("proses_msg").format(client.proses))
    if len(message.command) < 2:
        return await pros.edit(langs("give_lang").format(client.gagal, message.text.split()[0]))

    for lang, code in Tools.kode_bahasa.items():
        kd = message.text.split(None, 1)[1]
        if kd.lower() == code.lower():
            await ctx.db.set_var(client.me.id, "_translate", kd.lower())
            return await pros.edit(langs("langs_setto").format(client.sukses, lang, kd))


async def vremover_cmd(client, message, langs):

    prs = await animate_proses(message, client.proses, langs)
    rep = message.reply_to_message

    if not rep or not (rep.audio or rep.video or rep.voice):
        return await prs.edit(langs("reply_audio").format(client.gagal))

    replied = rep.audio or rep.video
    max_limit = 104857600

    if replied:
        if replied.file_size > max_limit:
            return await prs.edit(langs("limit_audio").format(client.gagal, "100Mb"))
        file_path = await rep.download()
        try:
            arg = await Tools.maelyn_upload(file_path)
            url = f"https://api.botcahx.eu.org/api/tools/voiceremover?url={arg}&apikey={API_BOTCAHX}"
            respon = await Tools.fetch.get(url)
            if respon.status_code != 200:
                return await prs.edit(langs("error").format(client.gagal, respon.status_code))

            data = respon.json()["result"]

            try:
                voice = data["vocal_path"]
                audio = data["instrumental_path"]
                send_voice = await client.send_audio(message.chat.id, voice, caption="<b>Vocal</b>")
                send_audio = await client.send_audio(message.chat.id, audio, caption="<b>Instruments</b>")
                return await prs.edit(
                    langs("vromver_result").format(
                        client.sukses,
                        data["error"],
                        data["message"],
                        rep.link,
                        send_voice.link,
                        rep.link,
                        send_audio.link,
                    ),
                    disable_web_page_preview=True,
                )
            except Exception as er:
                return await prs.edit(langs("error").format(client.gagal, str(er)))
        except Exception as er:
            return await prs.edit(langs("error").format(client.gagal, str(er)))


async def tts_cmd(client, message, langs):

    pros = await animate_proses(message, client.proses, langs)
    bhs = await client.get_translate()
    reply = message.reply_to_message or message
    if len(message.command) == 1 and not reply:
        return await pros.edit(langs("reply_needed").format(client.gagal))
    if reply:
        if not reply.text or reply.caption:
            return await pros.edit(langs("reply_needed").format(client.gagal))
    kata = client.get_text(message)
    gtts = TextToSpeech()
    file_path = await gtts.generate(kata, bhs)
    try:
        voice = io.BytesIO(file_path)
        voice.name = f"{client.me.id}.oog"
        await message.reply_voice(
            voice=voice,
            reply_to_message_id=reply.id,
        )
        return await pros.delete()
    except Exception as er:
        return await pros.edit(langs("error").format(client.gagal, str(er)))

    except FileNotFoundError:
        return await pros.delete()


async def stt_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    reply = message.reply_to_message
    if not reply or not reply.media:
        return await proses.edit(langs("reply_audio").format(client.gagal))
    bhs = await client.get_translate()
    try:
        file_path = await reply.download()
        wav_path = file_path + ".wav"
        subprocess.run(
            [
                "ffmpeg",
                "-i",
                file_path,
                "-acodec",
                "pcm_s16le",
                "-ar",
                "16000",
                wav_path,
            ],
            check=True,
        )

        recognizer = sr.Recognizer()
        with sr.AudioFile(wav_path) as source:
            audio_data = recognizer.record(source)
            try:
                text = recognizer.recognize_google(audio_data, language=bhs)
                await proses.edit(
                    langs("result_text").format(client.sukses, text),
                    disable_web_page_preview=True,
                )
            except Exception as error:
                return await proses.edit(langs("error").format(client.gagal, str(error)))
            finally:
                if os.path.exists(wav_path):
                    os.remove(wav_path)
                if os.path.exists(file_path):
                    os.remove(file_path)

    except Exception as error:
        return await proses.edit(langs("error").format(client.gagal, str(error)))


async def webdl_cmd(client, message, langs):
    if len(message.command) == 1:
        return await message.edit_or_reply(langs("give_url").format(client.gagal))

    url = message.command[1]

    source_code = download_website(url, langs)
    if source_code.startswith("An error occurred") or source_code.startswith("Failed to download"):
        return await message.edit_or_reply(source_code)
    else:
        with open("website.txt", "w", encoding="utf-8") as file:
            file.write(source_code)
        return await message.reply_document(
            document="website.txt",
            caption=url,
        )


async def webss_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    if len(message.command) < 3:
        device = "hp"
        if len(message.command) == 1:
            return await proses.edit(langs("give_url").format(client.gagal))
        link = message.command[1]
    else:
        device = message.command[1].lower()
        link = message.command[2]
    if not link.startswith("http"):
        return await proses.edit(langs("give_url").format(client.gagal))
    if device not in ["hp", "web", "tablet"]:
        device = "hp"

    api_map = {
        "hp": f"https://api.botcahx.eu.org/api/tools/sshp?url={link}&apikey={API_BOTCAHX}",
        "web": f"https://api.botcahx.eu.org/api/tools/ssweb?url={link}&apikey={API_BOTCAHX}",
        "tablet": f"https://api.botcahx.eu.org/api/tools/sstablet?url={link}&apikey={API_BOTCAHX}",
    }

    url = api_map[device]

    try:
        response = await Tools.fetch.get(url)
        if response.status_code != 200:
            return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

        content_type = response.headers.get("Content-Type", "")
        if "image" not in content_type:
            return await proses.edit(langs("error_status").format(client.gagal, response.status_code))

        file_path = f"webss_{uuid.uuid4().hex}.png"
        with open(file_path, "wb") as f:
            f.write(response.content)

        await proses.delete()
        return await message.reply_photo(file_path)

    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def create_fake_quote(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    reply = message.reply_to_message

    cmd = message.command

    if not reply and len(cmd) < 2:
        return await proses.edit(langs("reply_text").format(client.gagal))
    if reply:
        if not (reply.text or reply.caption):
            return await proses.edit(langs("empty_text").format(client.gagal))
        quote_text = reply.text or reply.caption
        user = reply.from_user or message.from_user
    else:
        username = cmd[1]
        try:
            user = await client.get_users(username)
        except Exception as e:
            return await proses.edit(langs("error").format(client.gagal, str(e)))
        quote_text = "..."
    try:
        if user.photo:
            pfp_io = await client.download_media(user.photo.big_file_id, in_memory=True)
            pfp_bytes = pfp_io.getvalue()
        else:
            pfp_bytes = None
    except Exception:
        pfp_bytes = None
    try:
        bahan = await imageman_helper.create_quote(quote_text, user.first_name, pfp_bytes, invert=True)
        output = io.BytesIO(bahan)
        output.name = "fakequote.png"
        await message.reply_photo(output)
        return await proses.delete()
    except Exception as e:
        logger.error(traceback.format_exc())
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def tovideo_cmd(client, message, langs):

    reply = message.reply_to_message
    proses = await animate_proses(message, client.proses, langs)
    if not reply:
        return await proses.edit(langs("reply_needed").format(client.gagal))
    if not (reply.sticker.is_animated or reply.sticker.is_video):
        return await proses.edit(langs("reply_sticker_animated").format(client.gagal))
    try:
        media_path = await reply.download()
        if media_path.endswith(".tgs"):
            return await proses.edit(langs("error_tgs").format(client.gagal))
        output = f"{client.me.id}_tovideo.mp4"
        cmd = f'ffmpeg -i "{media_path}" -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -preset fast -movflags +faststart "{output}" -y'
        _, err = await Tools.bash(cmd)
        if os.path.exists(output) and os.path.getsize(output) > 0:
            await message.reply_video(output)
            os.remove(output)
            os.remove(media_path)
            return await proses.delete()
        else:
            return await proses.edit(langs("error_tgs").format(client.gagal))
    except Exception as error:
        return await proses.edit(langs("error").format(client.gagal, str(error)))


async def writer_cmd(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    text = client.get_text(message)

    if not text:
        return await proses.edit(langs("empty_text").format(client.gagal))

    try:
        if message.reply_to_message and message.reply_to_message.photo:
            background = await message.reply_to_message.download(in_memory=True)
            image = await imageman_helper.writer(text, background.getvalue())
        else:
            image = await imageman_helper.writer(text, None)
        output = io.BytesIO(image)
        output.name = f"{client.me.id}_writer.jpg"
        await message.reply_photo(output)
        return await proses.delete()

    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def quote_handler(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)

    reply = message.reply_to_message

    cmd = message.command

    if not reply:
        return await proses.edit(langs("reply_needed").format(client.gagal))
    username = None
    color = random.choice(Quotly.colors)

    if len(cmd) > 1:
        if cmd[1].startswith("@"):
            username = cmd[1]
            if len(cmd) > 2:
                color = cmd[2]
        else:
            color = cmd[1]

    quote_text = (reply.text or reply.caption).html

    if reply.from_user:
        user = reply.from_user
        first_name = user.first_name or ""
        last_name = user.last_name or ""
        full_name = f"{first_name} {last_name}".strip()
    elif reply.sender_chat:
        user = reply.sender_chat
        full_name = user.title or "Channel"
    else:
        user = message.from_user
        first_name = user.first_name or ""
        last_name = user.last_name or ""
        full_name = f"{first_name} {last_name}".strip()

    if username:
        try:
            user_obj = await client.get_chat(username)
            if getattr(user_obj, "type") in [
                ChatType.GROUP,
                ChatType.SUPERGROUP,
                ChatType.CHANNEL,
            ]:
                full_name = user_obj.title
            else:
                first_name = user_obj.first_name or ""
                last_name = user_obj.last_name or ""
                full_name = f"{first_name} {last_name}".strip()
            user = user_obj
        except Exception as e:
            return await proses.edit(langs("error").format(client.gagal, str(e)))

    try:
        if hasattr(user, "photo") and user.photo:
            pfp_io = await client.download_media(user.photo.big_file_id, in_memory=True)
            pfp_bytes = pfp_io.getvalue()
        elif hasattr(user, "id"):
            try:
                chat_photos = [photo async for photo in client.get_chat_photos(user.id, limit=1)]
                if chat_photos:
                    pfp_io = await client.download_media(chat_photos[0].file_id, in_memory=True)
                    pfp_bytes = pfp_io.getvalue()
                else:
                    pfp_bytes = None
            except Exception:
                pfp_bytes = None
        else:
            pfp_bytes = None
    except Exception:
        pfp_bytes = None

    try:
        quote_image_bytes = await imageman_helper.create_quote(
            text=quote_text, user_name=full_name, pfp_bytes=pfp_bytes, bg_color=color
        )

        sticker_file = BytesIO(quote_image_bytes)
        sticker_file.name = "quote.webp"

        await message.reply_sticker(sticker_file)
        return await proses.delete()

    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))
