from src.command import startnest_cmd
from src.helpers import mycmd

__MODULE_ID__ = "starnest"


IS_PRO = True


@mycmd("starnest", scope="navy")
async def _(client, message, langs):
    return await startnest_cmd(client, message, langs)
