from src.command import spam_cmd
from src.helpers import mycmd

__MODULE_ID__ = "spam"


@mycmd(["spam", "dspam"], scope="navy")
async def _(client, message, langs):
    return await spam_cmd(client, message, langs)
