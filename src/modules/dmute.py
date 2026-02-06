from src.command import deleter_cmd, force_del_cmd
from src.helpers import mycmd

IS_PRO = True

__MODULE_ID__ = "dmute"


@mycmd(["dmute", "undmute", "getdmute"], scope="navy")
async def _(client, message, langs):
    return await deleter_cmd(client, message, langs)


@mycmd._costum_cmd("FORCE_DEL", scope="navy")
async def _(client, message, langs):
    return await force_del_cmd(client, message, langs)
