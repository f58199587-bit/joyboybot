from src.command import maker_img_cmd
from src.helpers import mycmd

__MODULE_ID__ = "maker"

IS_PRO = True


@mycmd("maker", scope="navy")
async def _(client, message, langs):
    return await maker_img_cmd(client, message, langs)
