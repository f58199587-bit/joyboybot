from src.command import setprefix_cmd
from src.helpers import mycmd

__MODULE_ID__ = "prefix"

IS_BASIC = True


@mycmd("setprefix", scope="navy")
async def _(client, message, langs):
    return await setprefix_cmd(client, message, langs)
