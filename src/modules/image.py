from src.command import edit_image_func, gif_cmd, pic_cmd, waifu_cmd
from src.helpers import mycmd

__MODULE_ID__ = "image"


@mycmd(["rbg", "blur", "negative", "miror", "invert", "grayscale", "sepia", "sharpen", "hell"], scope="navy")
async def _(client, message, langs):
    return await edit_image_func(client, message, langs)


@mycmd(["wall", "waifu"], scope="navy")
async def _(client, message, langs):
    return await waifu_cmd(client, message, langs)


@mycmd("pic", scope="navy")
async def _(client, message, langs):
    return await pic_cmd(client, message, langs)


@mycmd("gif", scope="navy")
async def _(client, message, langs):
    return await gif_cmd(client, message, langs)
