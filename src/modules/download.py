__MODULE_ID__ = "download"


from src.command import downloader_cmd
from src.helpers import mycmd


@mycmd("dl", scope="navy")
async def _(client, message, langs):
    return await downloader_cmd(client, message, langs)
