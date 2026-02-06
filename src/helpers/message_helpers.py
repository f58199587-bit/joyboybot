from datetime import datetime
from typing import Optional

from src.config import (
    BOT_ID,
    BOT_NAME,
    DEFAULT_PREFIXES,
    USENAME_OWNER,
    WaktuJakarta,
    ctx,
    ubot_prefixes,
)
from src.logs import logger


async def reply_same_type(message, mention_text=None):
    if message.text:
        return await message.reply_text(message.text)
    if message.photo:
        return await message.reply_photo(message.photo.file_id, caption=mention_text or message.caption)
    if message.video:
        return await message.reply_video(message.video.file_id, caption=mention_text or message.caption)
    if message.sticker:
        return await message.reply_sticker(message.sticker.file_id)
    if message.document:
        return await message.reply_document(message.document.file_id, caption=mention_text or message.caption)
    if message.audio:
        return await message.reply_audio(message.audio.file_id, caption=mention_text or message.caption)
    if message.voice:
        return await message.reply_voice(message.voice.file_id, caption=mention_text)
    if message.animation:
        return await message.reply_animation(message.animation.file_id)
    if message.location:
        return await message.reply_location(
            longitude=message.location.longitude,
            latitude=message.location.latitude,
        )
    if message.video_note:
        return await message.reply_video_note(message.video_note.file_id)


def get_user_info(user_id: int):
    client = ctx.session.get_session(user_id)
    if client:
        return {
            "first_name": client.me.first_name,
            "last_name": client.me.last_name or "",
            "username": client.me.username or "",
        }
    return {"first_name": "User", "last_name": str(user_id), "username": ""}


class MessageHelpers:

    # HTML formatting templates
    USER_MENTION = "<a href=tg://user?id={id}>{name}</a>"
    CODE_BLOCK = "<code>{text}</code>"
    SECTION_START = "<b>❏ {title}</b>"
    SECTION_ITEM = "<b>├ {label}:</b> {value}"
    SECTION_END = "<b>╰ {label}</b> {value}"

    @staticmethod
    def ReplyCheck(message):
        reply_id = None
        if message.reply_to_message:
            reply_id = message.reply_to_message.id
        elif not message.from_user:
            reply_id = message.id
        return reply_id

    @staticmethod
    async def _ads() -> str:
        txt = await ctx.db.get_var(BOT_ID, "ads")
        if txt:
            msg = txt
        else:
            msg = f"Masih kosong, jika ingin promosi ads hubungi {USENAME_OWNER}"
        return msg

    @classmethod
    def _format_user_mention(cls, user_id: int, first_name: str, last_name: Optional[str] = None) -> str:
        """Format user mention with full name"""
        full_name = f"{first_name} {last_name or ''}".strip()
        return cls.USER_MENTION.format(id=user_id, name=full_name)

    @classmethod
    def expired_message(cls, user_id: int) -> str:
        client = ctx.session.get_session(user_id)
        return f"""
{cls.SECTION_START.format(title="Notifikasi")}
{cls.SECTION_ITEM.format(
    label="Akun",
    value=cls._format_user_mention(client.me.id, client.me.first_name, client.me.last_name)
)}
{cls.SECTION_ITEM.format(label="ID", value=cls.CODE_BLOCK.format(text=client.me.id))}
{cls.SECTION_END.format(label="Status", value="Masa Aktif Telah Habis")}
"""

    @classmethod
    async def welcome_message(cls, client, message, langs) -> str:
        user_id = message.from_user.id
        member = ctx.session.get_session(user_id)
        if not member:
            return langs("start_msg").format(
                cls._format_user_mention(
                    message.from_user.id, message.from_user.first_name, message.from_user.last_name
                ),
                BOT_NAME,
                client.me.username,
            )

        expired = await ctx.db.get_expired_date(user_id)
        expired_indo = expired.astimezone(WaktuJakarta)
        now = datetime.now(WaktuJakarta)
        time_remaining = expired_indo - now
        hours_remaining = time_remaining.seconds // 3600
        days_remaining = time_remaining.days
        if days_remaining < 0:
            status_emoji = "🔴"
            status_text = langs("status_text_expired")
            remaining_text = langs("remaining_text_expired").format(abs(days_remaining))
        elif days_remaining == 0:
            status_emoji = "🟡"
            status_text = langs("status_text_day_0")
            remaining_text = langs("remaining_text_day_0").format(hours_remaining)
        elif days_remaining <= 3:
            status_emoji = "🟠"
            status_text = langs("status_text_day_3")
            remaining_text = langs("remaining_text_aktif").format(days_remaining)
        elif days_remaining <= 7:
            status_emoji = "🟡"
            status_text = langs("status_text_aktif")
            remaining_text = langs("remaining_text_aktif").format(days_remaining)
        else:
            status_emoji = "🟢"
            status_text = langs("status_text_aktif")
            remaining_text = langs("remaining_text_aktif").format(days_remaining)
        prefix = ubot_prefixes.get(user_id, DEFAULT_PREFIXES)
        plan = await ctx.db.get_var(user_id, "plan")
        plan = plan.capitalize() if plan != "is_pro" else "Pro"
        _token = await ctx.db.get_token(user_id)
        user_token = _token["token"] if _token else "-"
        return langs("start_msg_member").format(
            cls._format_user_mention(message.from_user.id, message.from_user.first_name, message.from_user.last_name),
            plan,
            " ".join(prefix),
            status_emoji,
            status_text,
            remaining_text,
            user_token,
        )

    @staticmethod
    async def userbot_list(start_index=0):
        user_list = ctx.session.get_list()
        total_users = len(user_list)
        end_index = min(start_index + 10, total_users)

        message_text = "<b>📋 Daftar Userbot</b>\n\n"

        for i in range(start_index, end_index):
            user_id = user_list[i]
            try:
                user_info = get_user_info(user_id)
                account_name = f"{user_info['first_name']} {user_info['last_name'] or ''}"
                message_text += f"<b>{i+1}.</b> {account_name} - <code>{user_id}</code>\n"
            except Exception:
                message_text += f"<b>{i+1}.</b> Unknown - <code>{user_id}</code>\n"

        message_text += f"\n<b>Menampilkan {start_index + 1}-{end_index} dari {total_users} userbot</b>"

        return message_text

    @staticmethod
    async def userbot_detail(count: int):
        try:
            user_id = ctx.session.get_list()[count]
            user_info = get_user_info(user_id)
            client = ctx.session.get_session(user_id)
            v2l = await ctx.db.get_var(user_id, "PASSWORD") or "-"
            expired_date = await ctx.db.get_expired_date(user_id)
            expir = expired_date.astimezone(WaktuJakarta).strftime("%Y-%m-%d %H:%M") if expired_date else "-"
            return f"""
<b>❏ Userbot ke </b> <code>{count + 1}/{ctx.session.get_count()}</code>
<b> ├ </b>
<b> ├ Akun:</b> <a href='tg://user?id={user_id}'>{user_info['first_name']} {user_info['last_name'] or ''}</a> 
<b> ├ ID:</b> <code>{user_id}</code>
<b> ├ No. Hp:</b> <code>{client.me.phone_number}</code>
<b> ├ Expired:</b> <code>{expir}</code>
<b> ╰ V2L:</b> <code>{v2l}</code> 
"""
        except Exception as e:
            logger.error(f"Error in userbot method: {e}")
            return f"<b>❌ Error: {e}</b>"

    @staticmethod
    async def userbot(count: int):
        try:
            user_id = ctx.session.get_list()[count]
            user_info = get_user_info(user_id)
            expired_date = await ctx.db.get_expired_date(user_id)

            if expired_date:
                expir = expired_date.astimezone(WaktuJakarta).strftime("%Y-%m-%d %H:%M")
            else:
                expir = "Unknown"

            return f"""
    <b>❏ Userbot ke </b> <code>{count + 1}/{ctx.session.get_count()}</code>
    <b> ├ Akun:</b> <a href='tg://user?id={user_id}'>{user_info['first_name']} {user_info['last_name'] or ''}</a> 
    <b> ├ ID:</b> <code>{user_id}</code>
    <b> ├ Username:</b> @{user_info['username'] or 'None'}
    <b> ╰ Expired:</b> <code>{expir}</code>
    """
        except Exception as e:
            logger.error(f"Error in userbot method: {e}")
            return f"<b>❌ Error: {e}</b>"

    @staticmethod
    def deak(X):
        return f"""
<b>Attention !!</b>
<b>Akun:</b> <a href=tg://user?id={X.me.id}>{X.me.first_name} {X.me.last_name or ''}</a>
<b>ID:</b> <code>{X.me.id}</code>
<b>Reason:</b> <code>ᴅɪ ʜᴀᴘᴜs ᴅᴀʀɪ ᴛᴇʟᴇɢʀᴀᴍ</code>
"""

    @staticmethod
    def format_rupiah(angka):
        return f"Rp{angka:,}".replace(",", ".")
