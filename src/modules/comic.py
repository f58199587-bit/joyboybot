__MODULE_ID__ = "comic"


from src.command import comic_cmd
from src.helpers import mycmd

IS_PRO = True


@mycmd("comic", scope="navy")
async def _(client, message, langs):
    return await comic_cmd(client, message, langs)
