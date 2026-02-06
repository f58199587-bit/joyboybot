from src.command import gempa_cmd
from src.helpers import mycmd

__MODULE_ID__ = "gempa"


IS_PRO = True


@mycmd("gempa", scope="navy")
async def _(client, message, langs):
    return await gempa_cmd(client, message, langs)
