from src.command import button_cmd, buttonch_cmd
from src.helpers import mycmd

__MODULE_ID__ = "button"


IS_BASIC = True


@mycmd("buttonch", scope="navy")
async def _(client, message, langs):
    return await buttonch_cmd(client, message, langs)


@mycmd("button", scope="navy")
async def _(client, message, langs):
    return await button_cmd(client, message, langs)
