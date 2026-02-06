from src.command import detcnn_cmd
from src.helpers import mycmd

__MODULE_ID__ = "news"
IS_PRO = True


@mycmd("news", scope="navy")
async def _(client, message, langs):
    return await detcnn_cmd(client, message, langs)
