from src.command import khodam_cmd
from src.helpers import mycmd

__MODULE_ID__ = "wapak"


IS_PRO = True


@mycmd(["khodam", "kodam", "wapak"], scope="navy")
async def _(client, message, langs):
    return await khodam_cmd(client, message, langs)
