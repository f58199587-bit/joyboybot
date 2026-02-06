import asyncio
import io
import random
from datetime import datetime, timedelta

from pyrogram import enums, types

from src.config import API_MAELYN, DEFAULT_PREFIXES, WaktuJakarta, ctx, ubot_prefixes
from src.helpers import (
    ImageManipulator,
    TelegramActions,
    Tools,
    animate_proses,
)

now = datetime.now(WaktuJakarta)
time_str = now.strftime("%I:%M %p")
date_str = now.strftime("%d %b %Y")
stats = {
    "retweets": f"{random.randint(10, 5000):,}".replace(",", "."),
    "quotes": f"{random.randint(5, 1000):,}".replace(",", "."),
    "likes": f"{random.randint(100, 20000):,}".replace(",", "."),
    "bookmarks": f"{random.randint(10, 2000):,}".replace(",", "."),
    "views": f"{random.randint(10000, 500000):,}".replace(",", "."),
}
imageman_helper = ImageManipulator()


def time_ago(dt: datetime) -> str:
    now = datetime.now(WaktuJakarta)
    diff = now - dt

    seconds = diff.total_seconds()

    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        m = int(seconds // 60)
        return f"{m} minute" if m == 1 else f"{m} minutes"
    elif seconds < 86400:
        h = int(seconds // 3600)
        return f"{h} hour" if h == 1 else f"{h} hours"
    else:
        d = int(seconds // 86400)
        return f"{d} day" if d == 1 else f"{d} days"


async def mail_cmd(client, message, langs):
    prs = await animate_proses(message, client.proses, langs)
    command = client.get_text(message)

    if not command:
        return await prs.edit(
            langs("mail_no_query").format(
                client.gagal,
                message.text.split()[0],
            )
        )

    try:
        if message.command[1] == "gen":
            url = f"https://api.maelyn.sbs/api/tempmail/generate?apikey={API_MAELYN}"
            response = await Tools.fetch.get(url)

            if response.status_code == 200:
                data = response.json()["result"]
                await ctx.db.set_var(client.me.id, "ID_MAIL", data.get("id_inbox"))
                return await prs.edit(
                    langs("mail_generated").format(client.sukses, data.get("email"), data.get("id_inbox"))
                )
            else:
                return await prs.edit(langs("error_status").format(client.gagal, response.status_code))

        elif message.command[1] == "otp":
            if len(message.command) > 2:
                ids = message.command[2]
                url = f"https://api.maelyn.sbs/api/tempmail/inbox?id_inbox={ids}&apikey={API_MAELYN}"
                response = await Tools.fetch.get(url)

                if response.status_code == 200:
                    data = response.json()["result"]
                    inbox_data = data["inbox"]

                    inbox_text = ""
                    if inbox_data:
                        for idx, mail in enumerate(inbox_data, 1):
                            inbox_text += langs("mail_item").format(
                                idx=idx,
                                sender=mail.get("senderName", "N/A"),
                                from_addr=mail.get("from", "N/A"),
                                subject=mail.get("subject", "N/A"),
                                message=mail.get("textBody", "N/A"),
                                received=int(mail.get("receivedAt", 0) / 1000),
                            )
                    else:
                        inbox_text = "[]"

                    return await prs.edit(
                        langs("mail_inbox").format(client.sukses, data.get("email"), data.get("id_inbox"), inbox_text)
                    )
                else:
                    return await prs.edit(langs("error_status").format(client.gagal, response.status_code))

            else:
                ids = await ctx.db.get_var(client.me.id, "ID_MAIL")
                if not ids:
                    return await prs.edit(langs("mail_no_id").format(client.gagal))

                url = f"https://api.maelyn.sbs/api/tempmail/inbox?id_inbox={str(ids)}&apikey={API_MAELYN}"
                response = await Tools.fetch.get(url)

                if response.status_code == 200:
                    data = response.json()["result"]
                    inbox_data = data["inbox"]

                    inbox_text = ""
                    if inbox_data:
                        for idx, mail in enumerate(inbox_data, 1):
                            inbox_text += langs("mail_item").format(
                                idx=idx,
                                sender=mail.get("senderName", "N/A"),
                                from_addr=mail.get("from", "N/A"),
                                subject=mail.get("subject", "N/A"),
                                message=mail.get("textBody", "N/A"),
                                received=int(mail.get("receivedAt", 0) / 1000),
                            )
                    else:
                        inbox_text = "[]"

                    return await prs.edit(
                        langs("mail_inbox").format(client.sukses, data.get("email"), data.get("id_inbox"), inbox_text)
                    )
                else:
                    return await prs.edit(langs("error_status").format(client.gagal, response.status_code))

        else:
            return await prs.edit(
                langs("mail_no_query").format(
                    client.gagal,
                    message.text.split()[0],
                )
            )

    except Exception as err:
        return await prs.edit(langs("error").format(client.gagal, str(err)))


async def task_cmd(client, message, langs):
    data = ctx.task_manager.get_active_tasks(client.me.id)
    if not data:
        return await message.edit_or_reply(langs("no_task_running"))

    msg = langs("list_task_header")
    for num, X in enumerate(data, 1):
        msg += langs("task_item").format(num, X)

    return await message.edit_or_reply(msg)


async def send_action_for_duration(message, proses, task_id, chat_id, action_type, duration, langs):
    client = message._client
    faker_actions = TelegramActions(client)

    action_methods = {
        "typing": faker_actions.typing,
        "record_voice": faker_actions.record_voice,
        "upload_video": faker_actions.upload_video,
        "record_video": faker_actions.record_video,
        "upload_photo": faker_actions.upload_photo,
        "choose_contact": faker_actions.choose_contact,
        "choose_sticker": faker_actions.choose_sticker,
        "find_location": faker_actions.find_location,
        "playing": faker_actions.playing,
        "record_video_note": faker_actions.record_video_note,
        "speaking": faker_actions.speaking,
        "upload_audio": faker_actions.upload_audio,
        "upload_document": faker_actions.upload_document,
        "upload_video_note": faker_actions.upload_video_note,
    }

    action_method = action_methods.get(action_type)

    if not action_method:
        available_actions = "\n".join([f"• `{action}`" for action in action_methods.keys()])
        await proses.edit(
            langs("action_not_supported").format(client.gagal, action_type, client.sukses, available_actions)
        )
        ctx.task_manager.end_task(task_id, client.me.id)
        return

    try:
        async with action_method(chat_id):
            start_time = asyncio.get_event_loop().time()
            while (
                ctx.task_manager.is_active(task_id, client.me.id)
                and asyncio.get_event_loop().time() - start_time < duration
            ):
                await asyncio.sleep(1)

    except Exception as err:
        await proses.edit(langs("error").format(client.gagal, str(err)))
    finally:
        ctx.task_manager.end_task(task_id, client.me.id)
    await proses.delete()


async def fake_action_cmd(client, message, langs):
    args = message.text.split()[1:]

    if len(args) < 1:
        available_actions = [
            "typing",
            "record_voice",
            "upload_video",
            "record_video",
            "upload_photo",
            "choose_contact",
            "choose_sticker",
            "find_location",
            "playing",
            "record_video_note",
            "speaking",
            "upload_audio",
            "upload_document",
            "upload_video_note",
        ]

        actions_list = "\n".join([f"• `{action}`" for action in available_actions])

        return await message.edit_or_reply(langs("fake_action_usage").format(message.text.split()[0], actions_list))

    action_type = args[0].lower()
    duration = 3600

    if len(args) > 1:
        try:
            duration = int(args[1])
            if duration <= 0 or duration > 86400:
                return await message.edit_or_reply(langs("invalid_duration_range").format(client.gagal))
        except ValueError:
            return await message.edit_or_reply(langs("give_seconds").format(client.gagal))

    proses_ = await client.get_costum_text()
    proses = await message.edit_or_reply(langs("proses_msg").format(client.proses, proses_[4]))
    chat_id = message.chat.id
    try:
        task_id = ctx.task_manager.start_task(client.me.id)
    except Exception as err:
        return await proses.edit(langs("error").format(client.gagal, str(err)))

    prefix = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
    await proses.edit(langs("fake_action_started").format(client.proses, action_type, duration, task_id, prefix[0]))

    return await send_action_for_duration(message, proses, task_id, chat_id, action_type, duration, langs)


async def parse_target_and_text(client, message, langs):
    reply = message.reply_to_message
    cmd = message.command

    if reply:
        if len(cmd) > 1 and cmd[1].startswith("@"):
            user = await client.get_chat(cmd[1])
            if user.type in [enums.ChatType.PRIVATE, enums.ChatType.BOT]:
                user = await client.get_users(cmd[1])

        else:
            user = reply.from_user or reply.sender_chat or message.from_user

        quote_text = reply.text or reply.caption or ""

        return user, quote_text, reply

    else:
        if len(cmd) < 3:
            return None, None, None

        user = await client.get_chat(cmd[1])
        if user.type in [enums.ChatType.PRIVATE, enums.ChatType.BOT]:
            user = await client.get_users(cmd[1])
        quote_text = " ".join(cmd[2:])
        return user, quote_text, None


async def make_tweet_post(client, message, proses, langs):

    user, quote_text, reply = await parse_target_and_text(client, message, langs)

    if not user:
        return await proses.edit(langs("fake_tweet_format").format(client.gagal, message.text.split()[0]))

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
    if isinstance(user, types.User):
        first_name = user.first_name
        last_name = user.last_name or ""
        user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = f"{first_name} {last_name}".strip()
    elif isinstance(user, types.Chat):
        user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = user.title
    else:
        first_name = user.first_name
        last_name = user.last_name or ""
        user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = f"{first_name} {last_name}".strip()

    try:
        bahan = await imageman_helper.create_fake_tweet(
            pfp_bytes,
            full_name,
            user_name,
            quote_text,
            time_str.lower(),
            date_str,
            stats,
        )

        out = io.BytesIO(bahan)
        out.name = "tweet.png"
        await message.reply_photo(out)
        return await proses.delete()
    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def make_ig_post(client, message, proses, langs):

    user, quote_text, reply = await parse_target_and_text(client, message, langs)

    if not user:
        return await proses.edit(langs("fake_ig_format").format(client.gagal, message.text.split()[0]))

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
    if reply.media:
        post_io = await reply.download(in_memory=True)
        post_bytes = post_io.getvalue()
    else:
        post_bytes = pfp_bytes
    if isinstance(user, types.User):
        first_name = user.first_name
        last_name = user.last_name or ""
        # user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = f"{first_name} {last_name}".strip()
    elif isinstance(user, types.Chat):
        # user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = user.title
    else:
        first_name = user.first_name
        last_name = user.last_name or ""
        # user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = f"{first_name} {last_name}".strip()
    try:
        bahan = await imageman_helper.create_fake_ig_post(
            pfp_bytes,
            full_name,
            post_bytes,
            quote_text,
            stats.get("likes"),
            time_ago(now - timedelta(minutes=random.randint(1, 180))),
        )

        out = io.BytesIO(bahan)
        out.name = "ig.png"
        await message.reply_photo(out)
        return await proses.delete()

    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def make_wa_post(client, message, proses, langs):

    user, quote_text, reply = await parse_target_and_text(client, message, langs)

    if not user:
        return await proses.edit(langs("fake_tweet_format").format(client.gagal, message.text.split()[0]))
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
    if isinstance(user, types.User):
        first_name = user.first_name
        last_name = user.last_name or ""
        # user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = f"{first_name} {last_name}".strip()
    elif isinstance(user, types.Chat):
        # user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = user.title
    else:
        first_name = user.first_name
        last_name = user.last_name or ""
        # user_name = user.username if hasattr(user, "username") else user.usernames[0].username
        full_name = f"{first_name} {last_name}".strip()
    try:
        bahan = await imageman_helper.create_fake_wa_chat(
            pfp_bytes,
            full_name,
            quote_text,
            time_str,
        )

        out = io.BytesIO(bahan)
        out.name = "wa.png"
        await message.reply_photo(out)
        return await proses.delete()

    except Exception as e:
        return await proses.edit(langs("error").format(client.gagal, str(e)))


async def create_fake_sosmed(client, message, langs):

    proses = await animate_proses(message, client.proses, langs)
    cmd = message.command
    if cmd[0] == "tweet":
        return await make_tweet_post(client, message, proses, langs)
    elif cmd[0] == "ig":
        return await make_ig_post(client, message, proses, langs)
    elif cmd[0] == "wa":
        return await make_wa_post(client, message, proses, langs)
