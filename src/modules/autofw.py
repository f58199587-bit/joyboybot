from src.command import autofw_cmd
from src.helpers import mycmd

__MODULE_ID__ = "autofw"

IS_PRO = True


@mycmd("autofw", scope="navy")
async def _(client, message, langs):
    return await autofw_cmd(client, message, langs)
