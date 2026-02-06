__MODULE_ID__ = "saweria"


from src.command import saweria_cmd
from src.helpers import mycmd

IS_BASIC = True


@mycmd("saweria", scope="navy")
async def _(client, message, langs):
    return await saweria_cmd(client, message, langs)
