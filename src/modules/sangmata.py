__MODULE_ID__ = "history"


from src.command import sangmata_cmd
from src.helpers import mycmd


@mycmd("sg", scope="navy")
async def _(client, message, langs):
    return await sangmata_cmd(client, message, langs)
