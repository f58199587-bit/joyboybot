__MODULE_ID__ = "img2text"


from src.command import img2text_cmd
from src.helpers import mycmd

IS_BASIC = True


@mycmd("img2text", scope="navy")
async def _(client, message, langs):
    return await img2text_cmd(client, message, langs)
