from src.command import blackbox_cmd
from src.helpers import mycmd

__MODULE_ID__ = "blackbox"


IS_PRO = True


@mycmd("blackbox", scope="navy")
async def _(client, message, langs):
    return await blackbox_cmd(client, message, langs)
