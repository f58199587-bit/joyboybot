from src.command import mail_cmd
from src.helpers import mycmd

__MODULE_ID__ = "mail"

IS_PRO = True


@mycmd("mail", scope="navy")
async def _(client, message, langs):
    return await mail_cmd(client, message, langs)
