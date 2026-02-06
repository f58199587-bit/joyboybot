import base64
import os
from io import BytesIO

import aiofiles
import aiohttp

from src.config import BOT_NAME, URL_LOGO

from .tools_helpers import Tools


class QuotlyException(Exception):
    pass


class Quotly:
    GAMBAR_KONTOL = """
⣠⡶⠚⠛⠲⢄⡀
⣼⠁ ⠀⠀⠀ ⠳⢤⣄
⢿⠀⢧⡀⠀⠀⠀⠀⠀⢈⡇
⠈⠳⣼⡙⠒⠶⠶⠖⠚⠉⠳⣄
⠀⠀⠈⣇⠀⠀⠀⠀⠀⠀⠀⠈⠳⣄
⠀⠀⠀⠘⣆ ⠀⠀⠀⠀ ⠀⠈⠓⢦⣀
⠀⠀⠀⠀⠈⢳⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠙⠲⢤
⠀⠀⠀⠀⠀⠀⠙⢦⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⢧
⠀⠀⠀⠀⠀⠀⠀⡴⠋⠓⠦⣤⡀⠀⠀⠀⠀⠀⠀⠀⠈⣇
⠀⠀⠀⠀⠀⠀⣸⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⡄
⠀⠀⠀⠀⠀⠀⣿⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⡇
⠀⠀⠀⠀⠀⠀⢹⡄⠀⠀⡄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⠃
⠀⠀⠀⠀⠀⠀⠀⠙⢦⣀⣳⡀⠀⠀⠀⠀⠀⠀⠀⠀⣰⠏
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠙⠛⢦⣀⣀⣀⣀⣠⡴⠚⠉
"""

    GAMBAR_TITIT = """
😋😋
😋😋😋
  😋😋😋
    😋😋😋
     😋😋😋
       😋😋😋
        😋😋😋
         😋😋😋
          😋😋😋
          😋😋😋
      😋😋😋😋
 😋😋😋😋😋😋
 😋😋😋  😋😋😋
    😋😋       😋😋
"""
    colors = [
        "White",
        "Navy",
        "DarkBlue",
        "MediumBlue",
        "Blue",
        "DarkGreen",
        "Green",
        "Teal",
        "DarkCyan",
        "DeepSkyBlue",
        "DarkTurquoise",
        "MediumSpringGreen",
        "Lime",
        "SpringGreen",
        "Aqua",
        "Cyan",
        "MidnightBlue",
        "DodgerBlue",
        "LightSeaGreen",
        "ForestGreen",
        "SeaGreen",
        "DarkSlateGray",
        "DarkSlateGrey",
        "LimeGreen",
        "MediumSeaGreen",
        "Turquoise",
        "RoyalBlue",
        "SteelBlue",
        "DarkSlateBlue",
        "MediumTurquoise",
        "Indigo",
        "DarkOliveGreen",
        "CadetBlue",
        "CornflowerBlue",
        "RebeccaPurple",
        "MediumAquaMarine",
        "DimGray",
        "DimGrey",
        "SlateBlue",
        "OliveDrab",
        "SlateGray",
        "SlateGrey",
        "LightSlateGray",
        "LightSlateGrey",
        "MediumSlateBlue",
        "LawnGreen",
        "Chartreuse",
        "Aquamarine",
        "Maroon",
        "Purple",
        "Olive",
        "Gray",
        "Grey",
        "SkyBlue",
        "LightSkyBlue",
        "BlueViolet",
        "DarkRed",
        "DarkMagenta",
        "SaddleBrown",
        "DarkSeaGreen",
        "LightGreen",
        "MediumPurple",
        "DarkViolet",
        "PaleGreen",
        "DarkOrchid",
        "YellowGreen",
        "Sienna",
        "Brown",
        "DarkGray",
        "DarkGrey",
        "LightBlue",
        "GreenYellow",
        "PaleTurquoise",
        "LightSteelBlue",
        "PowderBlue",
        "FireBrick",
        "DarkGoldenRod",
        "MediumOrchid",
        "RosyBrown",
        "DarkKhaki",
        "Silver",
        "MediumVioletRed",
        "IndianRed ",
        "Peru",
        "Chocolate",
        "Tan",
        "LightGray",
        "LightGrey",
        "Thistle",
        "Orchid",
        "GoldenRod",
        "PaleVioletRed",
        "Crimson",
        "Gainsboro",
        "Plum",
        "BurlyWood",
        "LightCyan",
        "Lavender",
        "DarkSalmon",
        "Violet",
        "PaleGoldenRod",
        "LightCoral",
        "Khaki",
        "AliceBlue",
        "HoneyDew",
        "Azure",
        "SandyBrown",
        "Wheat",
        "Beige",
        "WhiteSmoke",
        "MintCream",
        "GhostWhite",
        "Salmon",
        "AntiqueWhite",
        "Linen",
        "LightGoldenRodYellow",
        "OldLace",
        "Red",
        "Fuchsia",
        "Magenta",
        "DeepPink",
        "OrangeRed",
        "Tomato",
        "HotPink",
        "Coral",
        "DarkOrange",
        "LightSalmon",
        "Orange",
        "LightPink",
        "Pink",
        "Gold",
        "PeachPuff",
        "NavajoWhite",
        "Moccasin",
        "Bisque",
        "MistyRose",
        "BlanchedAlmond",
        "PapayaWhip",
        "LavenderBlush",
        "SeaShell",
        "Cornsilk",
        "LemonChiffon",
        "FloralWhite",
        "Snow",
        "Yellow",
        "LightYellow",
        "Ivory",
        "Black",
    ]

    def parse_reply_info(replied):
        if not replied:
            return {}
        name = "Unknown"
        emoji_status = None
        chat_id = None

        if replied.from_user:
            chat_id = replied.from_user.id
            name = replied.from_user.first_name
            if replied.from_user.last_name:
                name += f" {replied.from_user.last_name}"
            if getattr(replied.from_user, "emoji_status"):
                emoji_status = str(replied.from_user.emoji_status.custom_emoji_id)

        elif replied.sender_chat:
            chat_id = replied.sender_chat.id
            name = replied.sender_chat.title

        return {
            "chatId": chat_id,
            "entities": Tools.get_msg_entities(replied),
            "name": name,
            "text": replied.text or replied.caption or "",
            "emoji_status": emoji_status,
        }

    async def forward_info(reply):
        if reply.forward_from_chat:
            sid = reply.forward_from_chat.id
            title = reply.forward_from_chat.title
            name = title
            if getattr(reply.forward_from_chat, "photo"):
                photo = reply.forward_from_chat.photo.big_file_id
            else:
                photo = URL_LOGO
        elif reply.forward_from:
            sid = reply.forward_from.id
            try:
                try:
                    name = first_name = reply.forward_from.first_name
                except TypeError:
                    name = "Unknown"
                if reply.forward_from.last_name:
                    last_name = reply.forward_from.last_name
                    name = f"{first_name} {last_name}"
            except AttributeError:
                pass
            title = name
            if getattr(reply.forward_from, "photo"):
                photo = reply.forward_from.photo.big_file_id
            else:
                photo = URL_LOGO

        elif reply.forward_sender_name:
            title = name = reply.forward_sender_name
            sid = 0
            if getattr(reply.forward_sender_name, "photo"):
                photo = reply.forward_sender_name.photo.big_file_id
            else:
                photo = URL_LOGO

        elif reply.sender_chat:
            title = name = reply.sender_chat.title
            sid = reply.sender_chat.id
            if getattr(reply.sender_chat, "photo"):
                photo = reply.sender_chat.photo.big_file_id
            else:
                photo = URL_LOGO
        elif reply.from_user:
            try:
                sid = reply.from_user.id
                try:
                    name = first_name = reply.from_user.first_name
                except TypeError:
                    name = "Unknown"
                if reply.from_user.last_name:
                    last_name = reply.from_user.last_name
                    name = f"{first_name} {last_name}"
            except AttributeError:
                pass
            title = name
            if getattr(reply.from_user, "photo"):
                photo = reply.from_user.photo.big_file_id
            else:
                photo = URL_LOGO
        print(f"Extracted userid: {sid}, photo file_id: {photo}")
        return sid, title, name, photo

    async def t_or_c(message):
        if message.text:
            return message.text
        elif message.caption:
            return message.caption
        else:
            return ""

    async def get_emoji(message):
        if message.from_user:
            if getattr(message.from_user, "emoji_status"):
                emoji_status = str(message.from_user.emoji_status.custom_emoji_id)
            else:
                emoji_status = ""
        else:
            emoji_status = ""
        return emoji_status

    async def quotly(payload):
        r = await Tools.fetch.post("https://bot.lyo.su/quote/generate.png", json=payload)
        if r.status_code != 200:
            new_r = await Tools.fetch.post("http://localhost:3000/generate", json=payload)
            img_bytes = base64.b64decode(new_r.json()["result"]["image"])
            return img_bytes

        if not r.is_error:
            return r.read()
        else:
            raise QuotlyException(r.json())

    @staticmethod
    async def make_carbonara(code: str, bg_color: str, theme: str, language: str) -> BytesIO:
        url = "https://carbonara.solopov.dev/api/cook"
        json_data = {
            "code": code,
            "paddingVertical": "56px",
            "paddingHorizontal": "56px",
            "backgroundMode": "color",
            "backgroundColor": bg_color,
            "theme": theme,
            "language": language,
            "fontFamily": "Cascadia Code",
            "fontSize": "14px",
            "windowControls": True,
            "widthAdjustment": True,
            "lineNumbers": True,
            "firstLineNumber": 1,
            "name": f"{BOT_NAME}-Carbon",
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=json_data) as resp:
                return BytesIO(await resp.read())

    @staticmethod
    async def get_message_content(message):
        if message.text:
            return message.text, "text"
        elif message.document:
            doc = await message.download()
            async with aiofiles.open(doc, mode="r") as f:
                content = await f.read()
            os.remove(doc)
            return content, "document"
        return None, None
