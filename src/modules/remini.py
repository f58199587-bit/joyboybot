from src.command import remini_cmd
from src.helpers import mycmd

__MODULE_ID__ = "remini"


IS_PRO = True


@mycmd("remini", scope="navy")
async def _(client, message, langs):
    return await remini_cmd(client, message, langs)
