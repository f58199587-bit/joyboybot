import asyncio

from pyrogram import enums
from pyrogram.helpers import ikb

from src.config import (
    BOT_NAME,
    DEFAULT_PREFIXES,
    HELPABLE,
    USENAME_OWNER,
    ctx,
    ubot_prefixes,
)
from src.helpers import (
    ButtonUtils,
    Tools,
    auto_delete_message,
    paginate_categories,
)
from src.helpers.shared import clean_category_name, find_closest_suggestion


async def general_plugins(client, message, langs):
    try:
        user_id = message.from_user.id
        lang = client._client_langs.get(user_id, "gaul")
        text = message.text
        plan_map = {
            langs("plan_basic"): {
                "is_pro": False,
                "is_basic": True,
                "filter_func": lambda name, data: not data.get("is_pro", False),
                "remove_pro": True,
            },
            langs("plan_lite"): {
                "is_pro": False,
                "is_basic": False,
                "filter_func": lambda name, data: not data.get("is_pro", False) and not data.get("is_basic", False),
                "remove_pro": True,
            },
            langs("plan_pro"): {
                "is_pro": True,
                "is_basic": False,
                "filter_func": lambda name, data: True,
                "remove_pro": False,
            },
        }

        plan = plan_map[text]
        visible_helpable = {name: data for name, data in HELPABLE.items() if plan["filter_func"](name, data)}
        total_categories = len(
            set([data["strings"][lang].get("category", "Uncategorized") for data in visible_helpable.values()])
        )

        prefix = ubot_prefixes.get(user_id, DEFAULT_PREFIXES)
        text_help = await ctx.db.get_var(user_id, "text_help") or f"**🤖 {BOT_NAME} - {USENAME_OWNER}**"
        full = f"<a href=tg://user?id={user_id}>{message.from_user.first_name} {message.from_user.last_name or ''}</a>"

        msg = langs("plan_help").format(
            full, text, " ".join(prefix), len(visible_helpable), total_categories, text_help
        )

        await ctx.db.set_var(message.chat.id, "is_bot", True)

        if plan["is_pro"]:
            await ctx.db.set_var(message.chat.id, "is_bot_pro", True)
        else:
            await ctx.db.remove_var(message.chat.id, "is_bot_pro")

        if plan["is_basic"]:
            await ctx.db.set_var(message.chat.id, "is_bot_basic", True)
        else:
            await ctx.db.remove_var(message.chat.id, "is_bot_basic")

        sent_msg = await message.reply(
            msg,
            reply_markup=ikb(paginate_categories(0, visible_helpable, "help", lang)),
        )
        await ctx.task_manager.create_task(
            auto_delete_message(client, message.chat.id, sent_msg.id, delay=120), name=f"deleted_{sent_msg.id}"
        )
        return sent_msg
    except KeyError:
        return await message.reply("<b>Please /start again.</b>")


async def help_cmd(client, message, langs):

    plan = await ctx.db.get_var(client.me.id, "plan")
    lang = client._client_langs.get(client.me.id, "gaul")
    text_help2 = f"<blockquote>**🤖 {BOT_NAME} - {USENAME_OWNER}**</blockquote>"

    if plan == "is_pro":
        visible_helpable = HELPABLE
    elif plan == "basic":
        visible_helpable = {name: data for name, data in HELPABLE.items() if not data["is_pro"]}
    elif plan == "lite":
        visible_helpable = {
            name: data for name, data in HELPABLE.items() if not data["is_pro"] and not data["is_basic"]
        }

    if not client.get_arg(message):
        query = "help"
        chat_id = message.chat.id if len(message.command) < 2 else message.text.split()[1]
        try:
            inline = await ButtonUtils.send_inline_bot_result(
                message,
                chat_id,
                ctx.bot.me.username,
                query,
            )
            if inline:
                return await message.delete()
        except Exception as error:
            return await message.edit_or_reply(langs("error").format(client.gagal, str(error)))
    else:
        nama = f"{client.get_arg(message)}".lower()

        if nama == "markdown":
            return await message.edit_or_reply(langs("see_markdown").format(client.gagal))
        elif nama == "inline":
            inline_text = visible_helpable["inline"]["strings"][lang]["help"].format(ctx.bot.me.username, text_help2)
            return await message.edit_or_reply(inline_text)
        elif nama == "picture":
            if not message.reply_to_message:
                return await message.edit_or_reply(langs("reply_media").format(client.gagal))
            reply = message.reply_to_message
            if not reply.media:
                return await message.edit_or_reply(langs("reply_media").format(client.gagal))
            allowed_media_types = [
                enums.MessageMediaType.PHOTO,
                enums.MessageMediaType.VIDEO,
                enums.MessageMediaType.ANIMATION,
                enums.MessageMediaType.DOCUMENT,
                enums.MessageMediaType.AUDIO,
                enums.MessageMediaType.VOICE,
            ]
            if reply.media not in allowed_media_types:
                return await message.edit_or_reply(langs("reply_media").format(client.gagal))
            try:
                copy = await Tools.copy_or_download(client, message)
                sent = await client.send_message(ctx.bot.me.username, "/id HELP_MEDIA", reply_to_message_id=copy.id)
                await asyncio.sleep(1)
                await sent.delete()
                await copy.delete()
                type = ctx.state.get(client.me.id, "HELP_MEDIA")
                if not type:
                    return await message.edit_or_reply(langs("error").format(client.gagal, "Media info"))

                value = {
                    "type": type["type"],
                    "file_id": type["file_id"],
                }

                await ctx.db.set_var(client.me.id, "HELP_LOGO", value)
                return await message.edit_or_reply(
                    langs("media_to_text").format(client.sukses, reply.link, nama),
                    disable_web_page_preview=True,
                )
            except Exception as e:
                return await message.edit_or_reply(langs("error").format(client.gagal, str(e)))
        elif nama == "disable":
            await ctx.db.remove_var(client.me.id, "HELP_LOGO")
            return await message.edit_or_reply(langs("help_media_set").format(client.sukses, nama))

        pref = ubot_prefixes.get(client.me.id, DEFAULT_PREFIXES)
        x = next(iter(pref))

        category_match = await find_category_match(nama, visible_helpable, lang)
        if category_match:
            return await show_category_help(
                message,
                category_match,
                visible_helpable,
                x,
                langs,
                lang,
            )

        if nama in visible_helpable:
            return await message.edit_or_reply(
                visible_helpable[nama]["strings"][lang]["help"].format(x, text_help2),
            )
        else:
            suggestion = await find_closest_suggestion(nama, visible_helpable, lang)
            if suggestion:
                return await message.edit_or_reply(langs("help_suggestion").format(client.gagal, nama, suggestion))
            else:
                return await message.edit_or_reply(
                    langs("help_not_found").format(client.gagal, nama),
                )


async def find_category_match(query, visible_helpable, lang):
    all_categories = set(data["strings"][lang]["category"] for data in visible_helpable.values())

    category_mapping = {}
    for category in all_categories:
        clean_name = await clean_category_name(category)
        category_mapping[clean_name] = category

    query_clean = await clean_category_name(query)

    if query_clean in category_mapping:
        return category_mapping[query_clean]

    for category in all_categories:
        if category.lower() == query.lower():
            return category

    return None


async def show_category_help(message, category_name, visible_helpable, prefix, langs, lang):
    category_modules = []
    for name, data in visible_helpable.items():
        if data["strings"][lang]["category"] == category_name:
            category_modules.append(name)

    if not category_modules:
        return await message.edit_or_reply(
            langs("find_category").format(message._client.gagal, category_name),
        )

    category_text = langs("found_category").format(category_name, len(category_modules))

    for i, module in enumerate(category_modules, 1):
        category_text += f"{i}. <code>{module}</code>\n"

    category_text += langs("final_category").format(prefix)

    return await message.edit_or_reply(category_text)
