__MODULE_ID__ = "cat"


from src.command import cat_cmd
from src.helpers import mycmd


@mycmd("cats", scope="navy")
async def _(client, message, langs):
    return await cat_cmd(client, message, langs)
