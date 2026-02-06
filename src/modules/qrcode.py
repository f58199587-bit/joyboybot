from src.command import qrcode_cmd
from src.helpers import mycmd

__MODULE_ID__ = "qrcode"

IS_PRO = True


@mycmd("qr", scope="navy")
async def _(client, message, langs):
    return await qrcode_cmd(client, message, langs)
