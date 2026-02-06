from src.command import spam_bot
from src.helpers import mycmd

__MODULE_ID__ = "spambot"


@mycmd("limit", fakedevcmd=True, scope="navy")
async def _(client, message, langs):
    return await spam_bot(client, message, langs)
