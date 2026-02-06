from src.command import autoread_cmd
from src.helpers import mycmd

IS_PRO = True
__MODULE_ID__ = "autoread"


@mycmd("autoread", scope="navy")
async def _(client, message, langs):
    return await autoread_cmd(client, message, langs)
