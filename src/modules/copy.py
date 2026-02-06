__MODULE_ID__ = "copy"


from src.command import copyall_cmd
from src.helpers import mycmd

IS_BASIC = True


@mycmd("copymsg", scope="navy")
async def _(client, message, langs):
    return await copyall_cmd(client, message, langs)
