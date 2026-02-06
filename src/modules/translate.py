from src.command import lang_cmd, setlang_cmd, tr_cmd
from src.helpers import mycmd

__MODULE_ID__ = "translate"


IS_BASIC = True


@mycmd("tr", scope="navy")
async def _(client, message, langs):
    return await tr_cmd(client, message, langs)


@mycmd("lang", scope="navy")
async def _(client, message, langs):
    return await lang_cmd(client, message, langs)


@mycmd("setlang", scope="navy")
async def _(client, message, langs):
    return await setlang_cmd(client, message, langs)
