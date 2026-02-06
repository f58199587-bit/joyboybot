from src.command import userbot_setlang_cmd
from src.helpers import mycmd

__MODULE_ID__ = "language"


@mycmd("ublang", scope="navy")
async def _(client, message, langs):
    return await userbot_setlang_cmd(client, message, langs)
