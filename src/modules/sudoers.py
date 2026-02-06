from src.command import addsudo_cmd, delsudo_cmd, sudolist_cmd
from src.helpers import mycmd

__MODULE_ID__ = "sudoers"


@mycmd("addsudo", scope="navy")
async def _(client, message, langs):
    return await addsudo_cmd(client, message, langs)


@mycmd("delsudo", scope="navy")
async def _(client, message, langs):
    return await delsudo_cmd(client, message, langs)


@mycmd(["sudolist", "listsudo"], scope="navy")
async def _(client, message, langs):
    return await sudolist_cmd(client, message, langs)
