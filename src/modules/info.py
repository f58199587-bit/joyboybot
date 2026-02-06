from src.command import id_cmd, infoinline_cmd, mestats_cmd
from src.helpers import mycmd

__MODULE_ID__ = "info"


@mycmd("id", scope="navy")
async def _(client, message, langs):
    return await id_cmd(client, message, langs)


@mycmd("mestats", scope="navy")
async def _(client, message, langs):
    return await mestats_cmd(client, message, langs)


@mycmd("info", scope="navy")
async def _(client, message, langs):
    return await infoinline_cmd(client, message, langs)
