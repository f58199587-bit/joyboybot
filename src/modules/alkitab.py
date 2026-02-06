__MODULE_ID__ = "alkitab"


from src.command import alkitab_cmd
from src.helpers import mycmd

IS_BASIC = True


@mycmd("alkitab", scope="navy")
async def _(client, message, langs):
    return await alkitab_cmd(client, message, langs)
