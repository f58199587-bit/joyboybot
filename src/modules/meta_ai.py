__MODULE_ID__ = "metaai"


from src.command import metaai_cmd
from src.helpers import mycmd

IS_PRO = True


@mycmd("metaai", scope="navy")
async def _(client, message, langs):
    return await metaai_cmd(client, message, langs)
