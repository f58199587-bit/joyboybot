from src.command import apkan1_cmd, apkmoddy_cmd
from src.helpers import mycmd

__MODULE_ID__ = "apk"


IS_BASIC = True


@mycmd("an1", scope="navy")
async def _(client, message, langs):
    return await apkan1_cmd(client, message, langs)


@mycmd("moddy", scope="navy")
async def _(client, message, langs):
    return await apkmoddy_cmd(client, message, langs)
