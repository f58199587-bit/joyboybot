__MODULE_ID__ = "blocked"


from src.command import blocked_cmd
from src.helpers import mycmd

IS_BASIC = True


@mycmd(["unblockall", "blocked"], scope="navy")
async def _(client, message, langs):
    return await blocked_cmd(client, message, langs)
