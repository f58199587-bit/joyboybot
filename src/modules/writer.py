__MODULE_ID__ = "writer"


from src.command import writer_cmd
from src.helpers import mycmd


@mycmd("write", scope="navy")
async def _(client, message, langs):
    return await writer_cmd(client, message, langs)
