from src.command import maps_cmd
from src.helpers import mycmd

__MODULE_ID__ = "maps"


IS_PRO = True


@mycmd(["gps", "maps"], scope="navy")
async def _(client, message, langs):
    return await maps_cmd(client, message, langs)
