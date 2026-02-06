from src.command import toaudio_cmd, togif_cmd, toimg_cmd, tosticker_cmd, tovideo_cmd
from src.helpers import mycmd

__MODULE_ID__ = "convert"

IS_BASIC = True


@mycmd("toimg", scope="navy")
async def _(client, message, langs):
    return await toimg_cmd(client, message, langs)


@mycmd(["tosticker", "tostick"], scope="navy")
async def _(client, message, langs):
    return await tosticker_cmd(client, message, langs)


@mycmd("togif", scope="navy")
async def _(client, message, langs):
    return await togif_cmd(client, message, langs)


@mycmd(["tovideo", "tovid"], scope="navy")
async def _(client, message, langs):
    return await tovideo_cmd(client, message, langs)


@mycmd("toaudio", scope="navy")
async def _(client, message, langs):
    return await toaudio_cmd(client, message, langs)
