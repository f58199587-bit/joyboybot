from src.command import ocr_cmd
from src.helpers import mycmd

__MODULE_ID__ = "ocr"


IS_BASIC = True


@mycmd(["ocr", "read"], scope="navy")
async def _(client, message, langs):
    return await ocr_cmd(client, message, langs)
