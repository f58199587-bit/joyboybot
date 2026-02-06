from src.command import ignore_cmd
from src.helpers import mycmd

__MODULE_ID__ = "ignore"


IS_BASIC = True


@mycmd(["ignore", "reignore", "ignored"], scope="navy")
async def _(client, message, langs):
    return await ignore_cmd(client, message, langs)
