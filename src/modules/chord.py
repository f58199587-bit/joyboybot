from src.command import chord_cmd
from src.helpers import mycmd

__MODULE_ID__ = "chord"


IS_BASIC = True


@mycmd("chord", scope="navy")
async def _(client, message, langs):
    return await chord_cmd(client, message, langs)
