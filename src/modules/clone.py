__MODULE_ID__ = "clone"


from src.command import clone_cmd
from src.helpers import mycmd

IS_BASIC = True


@mycmd("clone", scope="navy")
async def _(client, message, langs):
    return await clone_cmd(client, message, langs)
